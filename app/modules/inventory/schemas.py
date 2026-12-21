from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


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



class InventoryLabelBatchCreate(BaseModel):
    product_ids: list[int] | None = Field(default=None, max_length=200)
    category_id: int | None = Field(default=None, gt=0)
    purchase_id: int | None = Field(default=None, gt=0)
    copies_per_product: int = Field(default=1, ge=1, le=100)

    @model_validator(mode="after")
    def require_one_selection_source(self):
        selectors = (
            bool(self.product_ids),
            self.category_id is not None,
            self.purchase_id is not None,
        )
        if sum(selectors) != 1:
            raise ValueError("Seleccione productos, una categoría o una recepción de compra.")
        if self.product_ids and len(self.product_ids) != len(set(self.product_ids)):
            raise ValueError("No repita productos en la selección de etiquetas.")
        return self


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
