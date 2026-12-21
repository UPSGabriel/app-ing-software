from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class InventoryLot(Base):
    __tablename__ = "lote_inventario"
    __table_args__ = (
        CheckConstraint("cant_actual >= 0", name="lot_quantity_nonnegative"),
        UniqueConstraint("id_producto", "numero_lote", name="uq_lote_producto_numero"),
    )

    id_lote: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_producto: Mapped[int] = mapped_column(ForeignKey("producto.id_producto", ondelete="RESTRICT"), nullable=False, index=True)
    numero_lote: Mapped[str] = mapped_column(String(30), nullable=False)
    fecha_caducidad: Mapped[date | None] = mapped_column(Date)
    cant_actual: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"), nullable=False)
    ubicacion: Mapped[str] = mapped_column(String(30), default="BODEGA", nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InventoryMovement(Base):
    __tablename__ = "movimiento_inventario"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="inventory_movement_quantity_positive"),
        CheckConstraint("stock_anterior >= 0 AND stock_nuevo >= 0", name="inventory_movement_stock_nonnegative"),
    )

    id_mov_inv: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_producto: Mapped[int] = mapped_column(ForeignKey("producto.id_producto", ondelete="RESTRICT"), nullable=False, index=True)
    id_lote: Mapped[int | None] = mapped_column(ForeignKey("lote_inventario.id_lote", ondelete="RESTRICT"), index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False)
    tipo_mov: Mapped[str] = mapped_column(String(25), nullable=False)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    stock_anterior: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    stock_nuevo: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    motivo: Mapped[str | None] = mapped_column(String(180))
