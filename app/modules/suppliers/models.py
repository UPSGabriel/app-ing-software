from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Supplier(Base):
    __tablename__ = "proveedor"

    id_proveedor: Mapped[int] = mapped_column(Integer, primary_key=True)
    ruc: Mapped[str] = mapped_column(String(13), unique=True, nullable=False, index=True)
    razon_social: Mapped[str] = mapped_column(String(120), nullable=False)
    nombre_comercial: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    contacto: Mapped[str | None] = mapped_column(String(80))
    condicion_pago: Mapped[str] = mapped_column(String(30), default="CONTADO", nullable=False)
    correo: Mapped[str | None] = mapped_column(String(254))
    direccion: Mapped[str | None] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(default=True, nullable=False)


class Purchase(Base):
    __tablename__ = "compra"
    __table_args__ = (
        CheckConstraint("subtotal >= 0 AND iva >= 0 AND total >= 0", name="purchase_amounts_nonnegative"),
        UniqueConstraint("id_proveedor", "numero_factura", name="uq_compra_proveedor_documento"),
    )

    id_compra: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_proveedor: Mapped[int] = mapped_column(ForeignKey("proveedor.id_proveedor", ondelete="RESTRICT"), nullable=False, index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False)
    numero_factura: Mapped[str] = mapped_column(String(40), nullable=False)
    fecha_compra: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    iva: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), default="PEDIDO", nullable=False)
    observacion: Mapped[str | None] = mapped_column(Text)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseDetail(Base):
    __tablename__ = "detalle_compra"
    __table_args__ = (
        CheckConstraint("cant_pedida > 0 AND cant_recibida >= 0 AND cant_recibida <= cant_pedida", name="purchase_detail_quantities_valid"),
        CheckConstraint("costo_unit >= 0 AND descuento >= 0 AND subtotal >= 0", name="purchase_detail_amounts_nonnegative"),
    )

    id_det_compra: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_compra: Mapped[int] = mapped_column(ForeignKey("compra.id_compra", ondelete="RESTRICT"), nullable=False, index=True)
    id_producto: Mapped[int] = mapped_column(ForeignKey("producto.id_producto", ondelete="RESTRICT"), nullable=False, index=True)
    cant_pedida: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    cant_recibida: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"), nullable=False)
    costo_unit: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    descuento: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
