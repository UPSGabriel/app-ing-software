from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=60)
    descripcion: str | None = Field(default=None, max_length=150)


class CategoryUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=60)
    descripcion: str | None = Field(default=None, max_length=150)
    activo: bool | None = None


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_categoria: int
    nombre: str
    descripcion: str | None
    activo: bool


class ProductCreate(BaseModel):
    codigo_barras: str = Field(min_length=1, max_length=30)
    nombre: str = Field(min_length=2, max_length=120)
    id_categoria: int = Field(gt=0)
    unidad_medida: str = Field(default="unidad", pattern=r"^(unidad|kg|litro)$")
    costo_unit: Decimal = Field(default=Decimal("0.0000"), ge=0, max_digits=12, decimal_places=4)
    precio_venta: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    tarifa_iva: Decimal = Field(default=Decimal("0.00"), ge=0, le=100, max_digits=5, decimal_places=2)
    stock_minimo: Decimal = Field(default=Decimal("0.000"), ge=0, max_digits=12, decimal_places=3)
    es_perecible: bool = False


class ProductUpdate(BaseModel):
    codigo_barras: str | None = Field(default=None, min_length=1, max_length=30)
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    id_categoria: int | None = Field(default=None, gt=0)
    unidad_medida: str | None = Field(default=None, pattern=r"^(unidad|kg|litro)$")
    costo_unit: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=4)
    precio_venta: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    tarifa_iva: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    stock_minimo: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3)
    es_perecible: bool | None = None
    activo: bool | None = None


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_producto: int
    id_categoria: int
    codigo_barras: str
    nombre: str
    unidad_medida: str
    costo_unit: Decimal
    precio_venta: Decimal
    tarifa_iva: Decimal
    stock_actual: Decimal
    stock_minimo: Decimal
    es_perecible: bool
    activo: bool
