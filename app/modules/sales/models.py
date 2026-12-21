from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Promotion(Base):
    __tablename__ = "promocion"

    id_promocion: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    valor_descuento: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=Decimal("0.0000"), nullable=False)
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_fin: Mapped[date] = mapped_column(Date, nullable=False)
    activa: Mapped[bool] = mapped_column(default=True, nullable=False)


class PromotionProduct(Base):
    __tablename__ = "promocion_producto"

    id_promocion: Mapped[int] = mapped_column(ForeignKey("promocion.id_promocion", ondelete="RESTRICT"), primary_key=True)
    id_producto: Mapped[int] = mapped_column(ForeignKey("producto.id_producto", ondelete="RESTRICT"), primary_key=True)
    cant_minima: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("1.000"), nullable=False)


class Sale(Base):
    __tablename__ = "venta"
    __table_args__ = (CheckConstraint("subtotal_0 >= 0 AND subtotal_iva >= 0 AND total_iva >= 0 AND total_pagar >= 0", name="sale_amounts_nonnegative"),)

    id_venta: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_turno: Mapped[int] = mapped_column(ForeignKey("caja_turno.id_turno", ondelete="RESTRICT"), nullable=False, index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("cliente.id_cliente", ondelete="RESTRICT"), nullable=False, index=True)
    num_secuencial: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    subtotal_0: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    subtotal_iva: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_iva: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_pagar: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    estado: Mapped[str] = mapped_column(String(15), default="BORRADOR", nullable=False)
    nota_espera: Mapped[str | None] = mapped_column(String(120))
    descuento_manual: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)


class SaleDetail(Base):
    __tablename__ = "detalle_venta"
    __table_args__ = (CheckConstraint("cantidad > 0 AND precio_unit >= 0 AND descuento >= 0 AND subtotal >= 0", name="sale_detail_values_valid"),)

    id_det_venta: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("venta.id_venta", ondelete="RESTRICT"), nullable=False, index=True)
    id_producto: Mapped[int] = mapped_column(ForeignKey("producto.id_producto", ondelete="RESTRICT"), nullable=False, index=True)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    precio_unit: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    costo_unit_snapshot: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=Decimal("0.0000"), nullable=False)
    descuento: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tarifa_iva: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)


class Payment(Base):
    __tablename__ = "pago"
    __table_args__ = (CheckConstraint("monto > 0 AND vuelto >= 0", name="payment_amounts_valid"),)

    id_pago: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("venta.id_venta", ondelete="RESTRICT"), nullable=False, index=True)
    medio_pago: Mapped[str] = mapped_column(String(20), nullable=False)
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    vuelto: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    referencia: Mapped[str | None] = mapped_column(String(80))
