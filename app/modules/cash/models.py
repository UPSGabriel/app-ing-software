from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, SmallInteger, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class CashShift(Base):
    __tablename__ = "caja_turno"
    __table_args__ = (
        CheckConstraint("fondo_inicial >= 0 AND efectivo_esperado >= 0", name="cash_shift_amounts_nonnegative"),
        Index("uq_caja_turno_abierto_por_caja", "numero_caja", unique=True, postgresql_where=text("estado = 'ABIERTO'")),
        Index("uq_caja_turno_abierto_por_usuario", "id_usuario", unique=True, postgresql_where=text("estado = 'ABIERTO'")),
    )

    id_turno: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False, index=True)
    numero_caja: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    fecha_apertura: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fondo_inicial: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    efectivo_esperado: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    efectivo_contado: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    tarjeta_contada: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    transferencia_contada: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    diferencia: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    observacion_cierre: Mapped[str | None] = mapped_column(String(250))
    estado: Mapped[str] = mapped_column(String(15), default="ABIERTO", nullable=False)


class CashMovement(Base):
    __tablename__ = "movimiento_caja"
    __table_args__ = (CheckConstraint("monto > 0", name="cash_movement_amount_positive"),)

    id_mov_caja: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_turno: Mapped[int] = mapped_column(ForeignKey("caja_turno.id_turno", ondelete="RESTRICT"), nullable=False, index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False)
    tipo_mov: Mapped[str] = mapped_column(String(15), nullable=False)
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    concepto: Mapped[str] = mapped_column(String(150), nullable=False)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
