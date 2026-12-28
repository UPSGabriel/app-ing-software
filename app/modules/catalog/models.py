from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Category(Base):
    __tablename__ = "categoria"
    __table_args__ = (CheckConstraint("length(trim(nombre)) >= 2", name="category_name_min_length"),)

    id_categoria: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    descripcion: Mapped[str | None] = mapped_column(String(150))
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Product(Base):
    __tablename__ = "producto"
    __table_args__ = (
        CheckConstraint("costo_unit >= 0", name="product_cost_nonnegative"),
        CheckConstraint("precio_venta > 0", name="product_sale_price_positive"),
        CheckConstraint("stock_actual >= 0", name="product_stock_nonnegative"),
        CheckConstraint("stock_minimo >= 0", name="product_min_stock_nonnegative"),
        CheckConstraint("tarifa_iva >= 0 AND tarifa_iva <= 100", name="product_vat_range"),
    )

    id_producto: Mapped[int] = mapped_column(primary_key=True)
    id_categoria: Mapped[int] = mapped_column(ForeignKey("categoria.id_categoria", ondelete="RESTRICT"), nullable=False, index=True)
    codigo_barras: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    unidad_medida: Mapped[str] = mapped_column(String(15), default="unidad", nullable=False)
    costo_unit: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=Decimal("0.0000"), nullable=False)
    precio_venta: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tarifa_iva: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    stock_actual: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"), nullable=False)
    stock_minimo: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"), nullable=False)
    es_perecible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
