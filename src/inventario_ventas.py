from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import re

from sqlalchemy import Integer, String, ForeignKey, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


MIN_PRICE = Decimal("0.01")
MAX_PRICE = Decimal("100000.00")
MIN_STOCK = 0
MAX_STOCK = 10000
MIN_CODE = 1
MAX_CODE = 999999
MAX_NAME_LEN = 60
MIN_NAME_LEN = 3
MIN_SALE_QTY = 1
MAX_DISCOUNT = Decimal("100")
MIN_DISCOUNT = Decimal("0")
IGV_RATE = Decimal("0.18")
VALID_RECEIPT_TYPES = {"BOLETA", "FACTURA"}
VALID_DOCUMENT_TYPES = {"DNI", "RUC", "CE"}
TWO_DECIMAL_PATTERN = re.compile(r"^-?\d+(\.\d{1,2})?$")
PRODUCT_NAME_PATTERN = re.compile(r"^[A-Za-z0-9ÁÉÍÓÚáéíóúÑñ ]+$")
CUSTOMER_NAME_PATTERN = re.compile(r"^[A-Za-zÁÉÍÓÚáéíóúÑñ ]+$")


class Base(DeclarativeBase):
    pass


class ProductModel(Base):
    __tablename__ = "products"

    code: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    price: Mapped[str] = mapped_column(String(16), nullable=False)
    stock: Mapped[int] = mapped_column(Integer, nullable=False)


class SaleModel(Base):
    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_code: Mapped[int] = mapped_column(ForeignKey("products.code"), nullable=False)
    product_name: Mapped[str] = mapped_column(String(60), nullable=False)
    customer: Mapped[str] = mapped_column(String(60), nullable=False)
    receipt_type: Mapped[str] = mapped_column(String(10), nullable=False)
    document_type: Mapped[str] = mapped_column(String(3), nullable=False)
    document_number: Mapped[str] = mapped_column(String(12), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    subtotal: Mapped[str] = mapped_column(String(16), nullable=False)
    discount_pct: Mapped[str] = mapped_column(String(8), nullable=False)
    net_amount: Mapped[str] = mapped_column(String(16), nullable=False)
    igv_amount: Mapped[str] = mapped_column(String(16), nullable=False)
    total: Mapped[str] = mapped_column(String(16), nullable=False)


def to_decimal(value: float | int | str | Decimal) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("Numeric value cannot be boolean")
    try:
        text = str(value).strip()
        if not text:
            raise ValueError("Numeric value is required")
        if "e" in text.lower():
            raise ValueError("Scientific notation is not allowed")
        if not TWO_DECIMAL_PATTERN.match(text):
            raise ValueError("Numeric value must have at most 2 decimal places")
        decimal_value = Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid numeric value: {exc}") from exc
    return decimal_value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_required_text(
    text: str,
    field: str,
    min_len: int = 1,
    max_len: int = MAX_NAME_LEN,
    pattern: re.Pattern[str] | None = None,
) -> str:
    if text is None:
        raise ValueError(f"The field '{field}' is required")
    if not isinstance(text, str):
        raise ValueError(f"The field '{field}' must be text")
    normalized = text.strip()
    if not normalized:
        raise ValueError(f"The field '{field}' is required")
    if len(normalized) < min_len:
        raise ValueError(f"The field '{field}' must have at least {min_len} characters")
    if len(normalized) > max_len:
        raise ValueError(f"The field '{field}' cannot exceed {max_len} characters")
    if "  " in normalized:
        raise ValueError(f"The field '{field}' cannot contain consecutive spaces")
    if pattern and not pattern.match(normalized):
        raise ValueError(f"The field '{field}' contains invalid characters")
    return normalized


def validate_int(value: int, field: str, min_value: int, max_value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"The field '{field}' must be an integer")
    if not (min_value <= value <= max_value):
        raise ValueError(f"The field '{field}' must be between {min_value} and {max_value}")
    return value


def validate_receipt_type(receipt_type: str) -> str:
    normalized = validate_required_text(receipt_type, "receipt_type", min_len=6, max_len=7).upper()
    if normalized not in VALID_RECEIPT_TYPES:
        raise ValueError("receipt_type must be BOLETA or FACTURA")
    return normalized


def validate_document(document_type: str, document_number: str, receipt_type: str) -> tuple[str, str]:
    doc_type = validate_required_text(document_type, "document_type", min_len=2, max_len=3).upper()
    doc_number = validate_required_text(document_number, "document_number", min_len=1, max_len=12)

    if doc_type not in VALID_DOCUMENT_TYPES:
        raise ValueError("document_type must be DNI, RUC or CE")

    if doc_type == "DNI":
        if not re.fullmatch(r"\d{8}", doc_number):
            raise ValueError("DNI must contain exactly 8 digits")
    elif doc_type == "RUC":
        if not re.fullmatch(r"\d{11}", doc_number):
            raise ValueError("RUC must contain exactly 11 digits")
        if not (doc_number.startswith("10") or doc_number.startswith("20")):
            raise ValueError("RUC must start with 10 or 20")
    elif doc_type == "CE":
        if not re.fullmatch(r"[A-Za-z0-9]{9,12}", doc_number):
            raise ValueError("CE must be alphanumeric with 9 to 12 characters")

    if receipt_type == "FACTURA" and doc_type != "RUC":
        raise ValueError("FACTURA requires a RUC document")
    if receipt_type == "BOLETA" and doc_type == "RUC":
        raise ValueError("BOLETA does not accept RUC")

    return doc_type, doc_number


@dataclass
class Product:
    code: int
    name: str
    price: Decimal
    stock: int


@dataclass
class Sale:
    product_code: int
    product_name: str
    customer: str
    receipt_type: str
    document_type: str
    document_number: str
    quantity: int
    subtotal: Decimal
    discount_pct: Decimal
    net_amount: Decimal
    igv_amount: Decimal
    total: Decimal


class InventorySalesSystem:
    def __init__(self, db_path: str = "inventory_sales.db") -> None:
        self.db_path = db_path
        self._engine = create_engine(f"sqlite:///{db_path}", future=True)
        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False, future=True)
        Base.metadata.create_all(self._engine)

    def close(self) -> None:
        self._engine.dispose()

    def __enter__(self) -> "InventorySalesSystem":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _validate_product(self, code: int, name: str, price: float | int | str | Decimal, stock: int) -> Product:
        code_ok = validate_int(code, "code", MIN_CODE, MAX_CODE)
        name_ok = validate_required_text(name, "name", min_len=MIN_NAME_LEN, pattern=PRODUCT_NAME_PATTERN)
        price_ok = to_decimal(price)
        if not (MIN_PRICE <= price_ok <= MAX_PRICE):
            raise ValueError(f"Price must be between {MIN_PRICE} and {MAX_PRICE}")
        stock_ok = validate_int(stock, "stock", MIN_STOCK, MAX_STOCK)
        return Product(code=code_ok, name=name_ok, price=price_ok, stock=stock_ok)

    def register_product(self, code: int, name: str, price: float | int | str | Decimal, stock: int) -> Product:
        product = self._validate_product(code, name, price, stock)
        with self._session_factory() as session:
            if session.get(ProductModel, product.code) is not None:
                raise ValueError("Product code is already registered")
            model = ProductModel(code=product.code, name=product.name, price=str(product.price), stock=product.stock)
            session.add(model)
            session.commit()
        return product

    def get_product(self, code: int) -> Product:
        code_ok = validate_int(code, "code", MIN_CODE, MAX_CODE)
        with self._session_factory() as session:
            model = session.get(ProductModel, code_ok)
            if model is None:
                raise ValueError("Product not found")
            return Product(code=model.code, name=model.name, price=Decimal(model.price), stock=model.stock)

    def restock_product(self, code: int, quantity: int) -> Product:
        code_ok = validate_int(code, "code", MIN_CODE, MAX_CODE)
        quantity_ok = validate_int(quantity, "restock quantity", 1, MAX_STOCK)
        with self._session_factory() as session:
            model = session.get(ProductModel, code_ok)
            if model is None:
                raise ValueError("Product not found")
            updated_stock = model.stock + quantity_ok
            if updated_stock > MAX_STOCK:
                raise ValueError(f"Stock cannot exceed {MAX_STOCK}")
            model.stock = updated_stock
            session.commit()
            return Product(code=model.code, name=model.name, price=Decimal(model.price), stock=model.stock)

    def sell_product(
        self,
        code: int,
        quantity: int,
        customer: str,
        discount_pct: float | int | str | Decimal = 0,
        receipt_type: str = "BOLETA",
        document_type: str = "DNI",
        document_number: str = "00000000",
    ) -> Sale:
        code_ok = validate_int(code, "code", MIN_CODE, MAX_CODE)
        quantity_ok = validate_int(quantity, "sold quantity", MIN_SALE_QTY, MAX_STOCK)
        customer_ok = validate_required_text(customer, "customer", min_len=MIN_NAME_LEN, pattern=CUSTOMER_NAME_PATTERN)
        receipt_type_ok = validate_receipt_type(receipt_type)
        document_type_ok, document_number_ok = validate_document(document_type, document_number, receipt_type_ok)
        discount = to_decimal(discount_pct)
        if not (MIN_DISCOUNT <= discount <= MAX_DISCOUNT):
            raise ValueError("Discount must be between 0 and 100")

        with self._session_factory() as session:
            model = session.get(ProductModel, code_ok)
            if model is None:
                raise ValueError("Product not found")
            if quantity_ok > model.stock:
                raise ValueError("Insufficient stock")

            price = Decimal(model.price)
            subtotal = (price * Decimal(quantity_ok)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            net_amount = (subtotal * (Decimal("100") - discount) / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            igv_amount = (net_amount * IGV_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total = (net_amount + igv_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            model.stock -= quantity_ok
            sale_model = SaleModel(
                product_code=model.code,
                product_name=model.name,
                customer=customer_ok,
                receipt_type=receipt_type_ok,
                document_type=document_type_ok,
                document_number=document_number_ok,
                quantity=quantity_ok,
                subtotal=str(subtotal),
                discount_pct=str(discount),
                net_amount=str(net_amount),
                igv_amount=str(igv_amount),
                total=str(total),
            )
            session.add(sale_model)
            session.commit()

            return Sale(
                product_code=model.code,
                product_name=model.name,
                customer=customer_ok,
                receipt_type=receipt_type_ok,
                document_type=document_type_ok,
                document_number=document_number_ok,
                quantity=quantity_ok,
                subtotal=subtotal,
                discount_pct=discount,
                net_amount=net_amount,
                igv_amount=igv_amount,
                total=total,
            )

    def total_sales(self) -> Decimal:
        with self._session_factory() as session:
            totals = session.scalars(select(SaleModel.total)).all()
            if not totals:
                return Decimal("0.00")
            total = sum((Decimal(item) for item in totals), Decimal("0.00"))
            return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def list_inventory(self) -> list[Product]:
        with self._session_factory() as session:
            rows = session.scalars(select(ProductModel).order_by(ProductModel.code)).all()
            return [Product(code=r.code, name=r.name, price=Decimal(r.price), stock=r.stock) for r in rows]

    def list_sales(self) -> list[Sale]:
        with self._session_factory() as session:
            rows = session.scalars(select(SaleModel).order_by(SaleModel.id)).all()
            return [
                Sale(
                    product_code=r.product_code,
                    product_name=r.product_name,
                    customer=r.customer,
                    receipt_type=r.receipt_type,
                    document_type=r.document_type,
                    document_number=r.document_number,
                    quantity=r.quantity,
                    subtotal=Decimal(r.subtotal),
                    discount_pct=Decimal(r.discount_pct),
                    net_amount=Decimal(r.net_amount),
                    igv_amount=Decimal(r.igv_amount),
                    total=Decimal(r.total),
                )
                for r in rows
            ]


def database_exists(db_path: str = "inventory_sales.db") -> bool:
    return Path(db_path).exists()
