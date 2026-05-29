from __future__ import annotations

from decimal import Decimal, InvalidOperation

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from inventario_ventas import InventorySalesSystem


console = Console()


def read_int(label: str) -> int:
    raw = Prompt.ask(label).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid integer value: '{raw}'") from exc


def read_decimal(label: str, default: str | None = None) -> Decimal:
    raw = Prompt.ask(label, default=default).strip()
    try:
        return Decimal(raw)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid decimal value: '{raw}'") from exc


def render_menu() -> None:
    menu_text = (
        "[bold cyan]1)[/bold cyan] Register product\n"
        "[bold cyan]2)[/bold cyan] Restock product\n"
        "[bold cyan]3)[/bold cyan] Sell product\n"
        "[bold cyan]4)[/bold cyan] List inventory\n"
        "[bold cyan]5)[/bold cyan] Sales report\n"
        "[bold red]0)[/bold red] Exit"
    )
    console.print(Panel(menu_text, title="Inventory & Sales CLI", border_style="blue"))


def show_inventory(system: InventorySalesSystem) -> None:
    table = Table(title="Inventory", header_style="bold magenta")
    table.add_column("Code", justify="right")
    table.add_column("Name")
    table.add_column("Price", justify="right")
    table.add_column("Stock", justify="right")

    for p in system.list_inventory():
        table.add_row(str(p.code), p.name, f"S/ {p.price}", str(p.stock))

    console.print(table)


def show_sales(system: InventorySalesSystem) -> None:
    table = Table(title="Sales", header_style="bold green")
    table.add_column("#", justify="right")
    table.add_column("Product")
    table.add_column("Customer")
    table.add_column("Receipt")
    table.add_column("Qty", justify="right")
    table.add_column("Net", justify="right")
    table.add_column("IGV", justify="right")
    table.add_column("Total", justify="right")

    for idx, sale in enumerate(system.list_sales(), start=1):
        receipt = f"{sale.receipt_type}-{sale.document_type}:{sale.document_number}"
        table.add_row(
            str(idx),
            f"{sale.product_code} - {sale.product_name}",
            sale.customer,
            receipt,
            str(sale.quantity),
            f"S/ {sale.net_amount}",
            f"S/ {sale.igv_amount}",
            f"S/ {sale.total}",
        )

    console.print(table)
    console.print(f"[bold]Accumulated sales total:[/bold] S/ {system.total_sales()}")


def run_cli() -> None:
    with InventorySalesSystem() as system:
        while True:
            try:
                render_menu()
                option = Prompt.ask("Select an option", choices=["0", "1", "2", "3", "4", "5"], default="4")

                if option == "0":
                    console.print("[bold green]Program finished.[/bold green]")
                    break

                if option == "1":
                    code = read_int("Code (1..999999)")
                    name = Prompt.ask("Product name")
                    price = read_decimal("Price (0.01..100000.00)")
                    stock = read_int("Initial stock (0..10000)")
                    system.register_product(code, name, price, stock)
                    console.print("[green]Product registered successfully.[/green]")

                elif option == "2":
                    code = read_int("Product code")
                    quantity = read_int("Restock quantity")
                    updated = system.restock_product(code, quantity)
                    console.print(f"[green]Updated stock:[/green] {updated.stock}")

                elif option == "3":
                    code = read_int("Product code")
                    customer = Prompt.ask("Customer name")
                    quantity = read_int("Quantity to sell")
                    discount = read_decimal("Discount % (0..100)", default="0")
                    receipt_type = Prompt.ask("Receipt type", choices=["BOLETA", "FACTURA"], default="BOLETA")
                    document_type = Prompt.ask("Document type", choices=["DNI", "RUC", "CE"], default="DNI")
                    document_number = Prompt.ask("Document number")

                    sale = system.sell_product(
                        code,
                        quantity,
                        customer,
                        discount,
                        receipt_type=receipt_type,
                        document_type=document_type,
                        document_number=document_number,
                    )
                    console.print(
                        f"[green]Sale recorded.[/green] Net: S/ {sale.net_amount} | IGV: S/ {sale.igv_amount} | Total: S/ {sale.total}"
                    )

                elif option == "4":
                    show_inventory(system)

                elif option == "5":
                    show_sales(system)

            except ValueError as exc:
                console.print(f"[bold red]Validation error:[/bold red] {exc}")
            except Exception as exc:  # pragma: no cover
                console.print(f"[bold red]Controlled unexpected error:[/bold red] {exc}")
