from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import sys

import pytest
from rich.console import Console


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cli_app  # noqa: E402


@dataclass
class DummyProduct:
    code: int
    name: str
    price: Decimal
    stock: int


@dataclass
class DummySale:
    product_code: int
    product_name: str
    customer: str
    receipt_type: str
    document_type: str
    document_number: str
    quantity: int
    net_amount: Decimal
    igv_amount: Decimal
    total: Decimal


class FakeSystem:
    def __init__(self) -> None:
        self.registered: list[tuple[int, str, Decimal, int]] = []
        self.restocked: list[tuple[int, int]] = []
        self.sold: list[tuple[int, int, str, Decimal, str, str, str]] = []

    def register_product(self, code: int, name: str, price: Decimal, stock: int) -> None:
        self.registered.append((code, name, price, stock))

    def restock_product(self, code: int, quantity: int):
        self.restocked.append((code, quantity))
        return DummyProduct(code=code, name="X", price=Decimal("1.00"), stock=99)

    def sell_product(
        self,
        code: int,
        quantity: int,
        customer: str,
        discount: Decimal,
        receipt_type: str,
        document_type: str,
        document_number: str,
    ):
        self.sold.append((code, quantity, customer, discount, receipt_type, document_type, document_number))
        return DummySale(
            product_code=code,
            product_name="X",
            customer=customer,
            receipt_type=receipt_type,
            document_type=document_type,
            document_number=document_number,
            quantity=quantity,
            net_amount=Decimal("10.00"),
            igv_amount=Decimal("1.80"),
            total=Decimal("11.80"),
        )

    def list_inventory(self):
        return [DummyProduct(1, "Arroz", Decimal("4.50"), 8)]

    def list_sales(self):
        return [
            DummySale(
                1,
                "Arroz",
                "Ana Ruiz",
                "BOLETA",
                "DNI",
                "12345678",
                2,
                Decimal("9.00"),
                Decimal("1.62"),
                Decimal("10.62"),
            )
        ]

    def total_sales(self) -> Decimal:
        return Decimal("10.62")


class FakeCtx:
    def __init__(self, system: FakeSystem):
        self.system = system

    def __enter__(self):
        return self.system

    def __exit__(self, exc_type, exc, tb):
        return None


def make_record_console() -> Console:
    return Console(record=True, width=120)


def test_read_int_and_decimal_errors(monkeypatch):
    monkeypatch.setattr(cli_app.Prompt, "ask", lambda *args, **kwargs: "ABC")
    with pytest.raises(ValueError, match="Invalid integer value"):
        cli_app.read_int("Code")

    with pytest.raises(ValueError, match="Invalid decimal value"):
        cli_app.read_decimal("Price")


def test_render_menu_and_tables(monkeypatch):
    fake_console = make_record_console()
    monkeypatch.setattr(cli_app, "console", fake_console)
    fake = FakeSystem()

    cli_app.render_menu()
    cli_app.show_inventory(fake)
    cli_app.show_sales(fake)

    out = fake_console.export_text()
    assert "Register product" in out
    assert "Inventory" in out
    assert "Sales" in out
    assert "Accumulated sales total" in out


def test_run_cli_register_and_exit(monkeypatch):
    fake_console = make_record_console()
    monkeypatch.setattr(cli_app, "console", fake_console)

    fake_system = FakeSystem()
    monkeypatch.setattr(cli_app, "InventorySalesSystem", lambda: FakeCtx(fake_system))

    answers = iter([
        "1",          # option register
        "100",        # code
        "Arroz Extra",# name
        "5.50",       # price
        "20",         # stock
        "0",          # exit
    ])
    monkeypatch.setattr(cli_app.Prompt, "ask", lambda *args, **kwargs: next(answers))

    cli_app.run_cli()

    assert fake_system.registered == [(100, "Arroz Extra", Decimal("5.50"), 20)]
    assert "Product registered successfully" in fake_console.export_text()


def test_run_cli_sell_and_exit(monkeypatch):
    fake_console = make_record_console()
    monkeypatch.setattr(cli_app, "console", fake_console)

    fake_system = FakeSystem()
    monkeypatch.setattr(cli_app, "InventorySalesSystem", lambda: FakeCtx(fake_system))

    answers = iter([
        "3",          # option sell
        "1",          # code
        "Ana Ruiz",   # customer
        "2",          # quantity
        "10",         # discount
        "BOLETA",     # receipt
        "DNI",        # doc type
        "12345678",   # doc number
        "0",          # exit
    ])
    monkeypatch.setattr(cli_app.Prompt, "ask", lambda *args, **kwargs: next(answers))

    cli_app.run_cli()

    assert len(fake_system.sold) == 1
    assert fake_system.sold[0][0] == 1
    assert "Sale recorded" in fake_console.export_text()


def test_run_cli_validation_error_path(monkeypatch):
    fake_console = make_record_console()
    monkeypatch.setattr(cli_app, "console", fake_console)

    fake_system = FakeSystem()
    monkeypatch.setattr(cli_app, "InventorySalesSystem", lambda: FakeCtx(fake_system))

    answers = iter([
        "1",          # option register
        "BAD",        # invalid int
        "0",          # then exit
    ])
    monkeypatch.setattr(cli_app.Prompt, "ask", lambda *args, **kwargs: next(answers))

    cli_app.run_cli()

    assert "Validation error" in fake_console.export_text()
