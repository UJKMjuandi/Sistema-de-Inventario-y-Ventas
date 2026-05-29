from decimal import Decimal
from pathlib import Path
import shutil
import uuid

import pytest
from sqlalchemy import inspect

from src.inventario_ventas import IGV_RATE, MAX_PRICE, MAX_STOCK, MIN_PRICE, InventorySalesSystem


def make_temp_dir() -> Path:
    root = Path("tests_runtime")
    root.mkdir(exist_ok=True)
    path = root / f"run_{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=False)
    return path


@pytest.fixture
def system():
    run_dir = make_temp_dir()
    db_path = run_dir / "inventory_test.db"
    app = InventorySalesSystem(str(db_path))
    yield app
    app.close()
    shutil.rmtree(run_dir, ignore_errors=True)


def test_creates_sqlite_file_and_tables():
    run_dir = make_temp_dir()
    db_path = run_dir / "data.db"
    app = InventorySalesSystem(str(db_path))
    try:
        assert db_path.exists()
        names = set(inspect(app._engine).get_table_names())
        assert "products" in names
        assert "sales" in names
    finally:
        app.close()
        shutil.rmtree(run_dir, ignore_errors=True)


def test_persists_data_between_instances():
    run_dir = make_temp_dir()
    db_path = run_dir / "persistence.db"

    app1 = InventorySalesSystem(str(db_path))
    app1.register_product(101, "Arroz Extra", "10.50", 20)
    app1.sell_product(101, 2, "Ana Ruiz", 10, "BOLETA", "DNI", "12345678")
    app1.close()

    app2 = InventorySalesSystem(str(db_path))
    try:
        product = app2.get_product(101)
        sales = app2.list_sales()
        assert product.stock == 18
        assert len(sales) == 1
        assert sales[0].receipt_type == "BOLETA"
        assert sales[0].document_number == "12345678"
    finally:
        app2.close()
        shutil.rmtree(run_dir, ignore_errors=True)


def test_pe_valid_product_registration(system):
    product = system.register_product(100, "Arroz Extra", "10.50", 20)
    assert product.code == 100
    assert product.name == "Arroz Extra"
    assert product.price == Decimal("10.50")
    assert product.stock == 20


def test_pe_duplicate_product_code_invalid(system):
    system.register_product(100, "Azucar", "5.00", 10)
    with pytest.raises(ValueError, match="Product code is already registered"):
        system.register_product(100, "Aceite", "7.00", 8)


def test_pe_empty_product_name_invalid(system):
    with pytest.raises(ValueError, match="The field 'name' is required"):
        system.register_product(101, "   ", "12.00", 10)


def test_pe_invalid_product_name_characters(system):
    with pytest.raises(ValueError, match="contains invalid characters"):
        system.register_product(101, "Leche@123", "12.00", 10)


def test_pe_non_numeric_price_invalid(system):
    with pytest.raises(ValueError, match="Invalid numeric value"):
        system.register_product(102, "Leche", "abc", 4)


def test_pe_valid_sale_with_dni_boleta(system):
    system.register_product(103, "Fideo", "4.00", 5)
    sale = system.sell_product(103, 2, "Ana Ruiz", 0, "BOLETA", "DNI", "12345678")
    assert sale.total == Decimal("9.44")
    assert sale.igv_amount == Decimal("1.44")
    assert system.get_product(103).stock == 3


def test_pe_valid_sale_with_ruc_factura(system):
    system.register_product(104, "Atun", "6.50", 3)
    sale = system.sell_product(104, 1, "Comercial Andina", 0, "FACTURA", "RUC", "20123456789")
    assert sale.receipt_type == "FACTURA"
    assert sale.document_type == "RUC"


def test_pe_insufficient_stock_invalid(system):
    system.register_product(105, "Pan", "0.80", 3)
    with pytest.raises(ValueError, match="Insufficient stock"):
        system.sell_product(105, 4, "Luis Diaz", 0, "BOLETA", "DNI", "12345678")


def test_pe_invoice_requires_ruc(system):
    system.register_product(106, "Azucar", "3.20", 20)
    with pytest.raises(ValueError, match="FACTURA requires a RUC document"):
        system.sell_product(106, 1, "Ana Ruiz", 0, "FACTURA", "DNI", "12345678")


def test_pe_boleta_disallows_ruc(system):
    system.register_product(107, "Leche", "4.80", 20)
    with pytest.raises(ValueError, match="BOLETA does not accept RUC"):
        system.sell_product(107, 1, "Ana Ruiz", 0, "BOLETA", "RUC", "20123456789")


@pytest.mark.parametrize(
    "price,expected_error",
    [
        (MIN_PRICE, None),
        (MAX_PRICE, None),
        (Decimal("0.00"), "Price must be between"),
        (Decimal("100000.01"), "Price must be between"),
    ],
)
def test_avl_product_price(system, price, expected_error):
    if expected_error is None:
        code = 200 if Decimal(price) == MIN_PRICE else 201
        product = system.register_product(code, "Producto Precio", price, 1)
        assert product.price == Decimal(price).quantize(Decimal("0.01"))
    else:
        with pytest.raises(ValueError, match=expected_error):
            system.register_product(202, "Producto Precio", price, 1)


@pytest.mark.parametrize(
    "stock,expected_error",
    [
        (0, None),
        (MAX_STOCK, None),
        (-1, "The field 'stock' must be between"),
        (MAX_STOCK + 1, "The field 'stock' must be between"),
    ],
)
def test_avl_initial_stock(system, stock, expected_error):
    if expected_error is None:
        code = 300 if stock == 0 else 301
        product = system.register_product(code, "Producto Stock", "2.00", stock)
        assert product.stock == stock
    else:
        with pytest.raises(ValueError, match=expected_error):
            system.register_product(302, "Producto Stock", "2.00", stock)


@pytest.mark.parametrize(
    "quantity,expected_error",
    [
        (1, None),
        (5, None),
        (0, "The field 'sold quantity' must be between"),
        (6, "Insufficient stock"),
    ],
)
def test_avl_sale_quantity(system, quantity, expected_error):
    system.register_product(400, "Gaseosa", "3.50", 5)
    if expected_error is None:
        sale = system.sell_product(400, quantity, "Carlos Mena", 0, "BOLETA", "DNI", "12345678")
        assert sale.quantity == quantity
    else:
        with pytest.raises(ValueError, match=expected_error):
            system.sell_product(400, quantity, "Carlos Mena", 0, "BOLETA", "DNI", "12345678")


@pytest.mark.parametrize(
    "discount,expected_error",
    [
        (0, None),
        (100, None),
        (-1, "Discount must be between 0 and 100"),
        (101, "Discount must be between 0 and 100"),
    ],
)
def test_avl_discount(system, discount, expected_error):
    system.register_product(500, "Cafe", "10.00", 10)
    if expected_error is None:
        sale = system.sell_product(500, 2, "Maria Quispe", discount, "BOLETA", "DNI", "12345678")
        assert sale.total >= Decimal("0.00")
    else:
        with pytest.raises(ValueError, match=expected_error):
            system.sell_product(500, 2, "Maria Quispe", discount, "BOLETA", "DNI", "12345678")


def test_avl_restock_above_limit(system):
    system.register_product(600, "Harina", "2.20", MAX_STOCK)
    with pytest.raises(ValueError, match="Stock cannot exceed"):
        system.restock_product(600, 1)


def test_avl_more_than_two_decimals_invalid(system):
    with pytest.raises(ValueError, match="at most 2 decimal places"):
        system.register_product(700, "Yogurt", "5.999", 5)


def test_avl_scientific_notation_invalid(system):
    with pytest.raises(ValueError, match="Scientific notation is not allowed"):
        system.register_product(701, "Queso", "1e3", 5)


def test_avl_document_number_dni_length(system):
    system.register_product(702, "Queso", "12.00", 10)
    with pytest.raises(ValueError, match="DNI must contain exactly 8 digits"):
        system.sell_product(702, 1, "Ana Ruiz", 0, "BOLETA", "DNI", "1234")


def test_avl_document_number_ruc_length(system):
    system.register_product(703, "Queso", "12.00", 10)
    with pytest.raises(ValueError, match="RUC must contain exactly 11 digits"):
        system.sell_product(703, 1, "Comercial Andina", 0, "FACTURA", "RUC", "20123")


def test_total_sales_report_with_igv(system):
    system.register_product(800, "Azucar Rubia", "4.00", 20)
    sale1 = system.sell_product(800, 2, "Rosa Diaz", 0, "BOLETA", "DNI", "12345678")
    sale2 = system.sell_product(800, 3, "Luis Arce", 10, "BOLETA", "DNI", "87654321")
    expected_total = (sale1.total + sale2.total).quantize(Decimal("0.01"))
    assert system.total_sales() == expected_total


def test_igv_rate_is_18_percent(system):
    system.register_product(801, "Aceite", "10.00", 10)
    sale = system.sell_product(801, 1, "Ana Ruiz", 0, "BOLETA", "DNI", "12345678")
    expected_igv = (sale.net_amount * IGV_RATE).quantize(Decimal("0.01"))
    assert sale.igv_amount == expected_igv


@pytest.mark.parametrize("bad_code", [0, -1, 1_000_000, True, 1.5, "1"])
def test_product_code_strict_validation(system, bad_code):
    with pytest.raises(ValueError, match="code"):
        system.register_product(bad_code, "Arroz", "4.00", 10)


@pytest.mark.parametrize("bad_stock", [-1, 10001, True, 1.2, "4"])
def test_product_stock_strict_validation(system, bad_stock):
    with pytest.raises(ValueError, match="stock"):
        system.register_product(900, "Arroz", "4.00", bad_stock)


@pytest.mark.parametrize("bad_price", ["", "  ", "1.234", "1e2", True])
def test_product_price_strict_validation(system, bad_price):
    with pytest.raises(ValueError, match="Numeric|Price|numeric"):
        system.register_product(901, "Arroz", bad_price, 10)


@pytest.mark.parametrize("bad_name", ["ab", "a" * 61, "Arroz  Extra", "Arroz@", None])
def test_product_name_strict_validation(system, bad_name):
    with pytest.raises(ValueError, match="name"):
        system.register_product(902, bad_name, "4.00", 10)


def test_get_product_not_found(system):
    with pytest.raises(ValueError, match="Product not found"):
        system.get_product(999)


@pytest.mark.parametrize("bad_qty", [0, -1, True, 1.1, "2"])
def test_restock_quantity_strict_validation(system, bad_qty):
    system.register_product(903, "Aceite", "9.00", 10)
    with pytest.raises(ValueError, match="restock quantity"):
        system.restock_product(903, bad_qty)


def test_restock_product_not_found(system):
    with pytest.raises(ValueError, match="Product not found"):
        system.restock_product(999, 1)


@pytest.mark.parametrize("receipt", ["", "TICKET", "FACT", "BOLETAA"])
def test_invalid_receipt_type(system, receipt):
    system.register_product(904, "Leche", "5.00", 10)
    with pytest.raises(ValueError, match="receipt_type"):
        system.sell_product(904, 1, "Ana Ruiz", 0, receipt, "DNI", "12345678")


@pytest.mark.parametrize("doc_type", ["", "PASS", "R", "123"])
def test_invalid_document_type(system, doc_type):
    system.register_product(905, "Leche", "5.00", 10)
    with pytest.raises(ValueError, match="document_type"):
        system.sell_product(905, 1, "Ana Ruiz", 0, "BOLETA", doc_type, "12345678")


def test_invalid_ruc_prefix(system):
    system.register_product(906, "Leche", "5.00", 10)
    with pytest.raises(ValueError, match="RUC must start with 10 or 20"):
        system.sell_product(906, 1, "Empresa SAC", 0, "FACTURA", "RUC", "30123456789")


def test_invalid_ce_format(system):
    system.register_product(907, "Leche", "5.00", 10)
    with pytest.raises(ValueError, match="CE must be alphanumeric"):
        system.sell_product(907, 1, "John Doe", 0, "BOLETA", "CE", "ABC-123")


def test_customer_name_strict_validation(system):
    system.register_product(908, "Leche", "5.00", 10)
    with pytest.raises(ValueError, match="customer"):
        system.sell_product(908, 1, "A", 0, "BOLETA", "DNI", "12345678")


@pytest.mark.parametrize("discount", ["", "1.111", "abc", "1e1", True])
def test_discount_format_validation(system, discount):
    system.register_product(909, "Cafe", "10.00", 10)
    with pytest.raises(ValueError, match="Discount|Numeric|numeric"):
        system.sell_product(909, 1, "Ana Ruiz", discount, "BOLETA", "DNI", "12345678")


def test_sale_rounding_behavior(system):
    system.register_product(910, "Producto X", "3.33", 10)
    sale = system.sell_product(910, 3, "Ana Ruiz", "12.50", "BOLETA", "DNI", "12345678")
    assert sale.subtotal == Decimal("9.99")
    assert sale.net_amount == Decimal("8.74")
    assert sale.igv_amount == Decimal("1.57")
    assert sale.total == Decimal("10.31")


def test_list_inventory_is_sorted_by_code(system):
    system.register_product(915, "Prod B", "1.00", 1)
    system.register_product(912, "Prod A", "1.00", 1)
    system.register_product(920, "Prod C", "1.00", 1)
    codes = [p.code for p in system.list_inventory()]
    assert codes == sorted(codes)


def test_list_sales_keeps_insertion_order(system):
    system.register_product(930, "Prod A", "2.00", 10)
    sale1 = system.sell_product(930, 1, "Ana Ruiz", 0, "BOLETA", "DNI", "12345678")
    sale2 = system.sell_product(930, 1, "Luis Arce", 0, "BOLETA", "DNI", "87654321")
    sales = system.list_sales()
    assert sales[0].customer == sale1.customer
    assert sales[1].customer == sale2.customer


def test_total_sales_zero_when_no_sales(system):
    assert system.total_sales() == Decimal("0.00")


def test_database_file_exists_after_init():
    run_dir = make_temp_dir()
    db_path = run_dir / "db_exists_check.db"
    app = InventorySalesSystem(str(db_path))
    try:
        assert db_path.exists()
    finally:
        app.close()
        shutil.rmtree(run_dir, ignore_errors=True)
