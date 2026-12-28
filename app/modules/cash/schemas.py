from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class CashOpenCreate(BaseModel):
    numero_caja: int = Field(ge=1, le=99)
    fondo_inicial: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class CashMovementCreate(BaseModel):
    tipo_mov: str = Field(pattern=r"^(INGRESO|EGRESO)$")
    monto: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    concepto: str = Field(min_length=3, max_length=150)


class CashCloseCreate(BaseModel):
    denominaciones: dict[str, int]
    tarjeta_contada: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    transferencia_contada: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    observacion: str | None = Field(default=None, max_length=250)


class CashShiftRead(BaseModel):
    id_turno: int
    id_usuario: int
    numero_caja: int
    fecha_apertura: datetime
    fecha_cierre: datetime | None
    fondo_inicial: Decimal
    efectivo_esperado: Decimal
    efectivo_contado: Decimal | None
    tarjeta_contada: Decimal | None
    transferencia_contada: Decimal | None
    diferencia: Decimal | None
    estado: str


class CashMovementRead(BaseModel):
    id_mov_caja: int
    id_turno: int
    id_usuario: int
    tipo_mov: str
    monto: Decimal
    concepto: str
    fecha_hora: datetime
