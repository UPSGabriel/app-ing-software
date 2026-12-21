from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class InventoryAdjustmentCreate(BaseModel):
    id_producto: int = Field(gt=0)
    tipo: str = Field(pattern=r"^(ENTRADA|SALIDA)$")
    cantidad: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    motivo: str = Field(min_length=5, max_length=180)
    numero_lote: str | None = Field(default=None, min_length=1, max_length=30)
    fecha_caducidad: date | None = None
    ubicacion: str = Field(default="BODEGA", min_length=1, max_length=30)


class InventoryLabelCreate(BaseModel):
    copias: int = Field(default=1, ge=1, le=100)


class InventoryLabelRead(BaseModel):
    id_producto: int
    nombre: str
    codigo_barras: str
    formato_codigo: str
    precio_base: Decimal
    tarifa_iva: Decimal
    precio_final: Decimal
    unidad_medida: str
    copias: int


class InventoryMovementRead(BaseModel):
    id_mov_inv: int
    id_producto: int
    nombre_producto: str
    id_lote: int | None
    tipo_mov: str
    cantidad: Decimal
    stock_anterior: Decimal
    stock_nuevo: Decimal
    fecha_hora: datetime
    motivo: str | None


class InventoryAlertRead(BaseModel):
    tipo_alerta: str
    id_producto: int
    nombre_producto: str
    codigo_barras: str
    stock_actual: Decimal
    stock_minimo: Decimal
    id_lote: int | None = None
    fecha_caducidad: date | None = None
    cantidad_lote: Decimal | None = None
    mensaje: str
