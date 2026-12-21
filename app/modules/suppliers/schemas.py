from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SupplierCreate(BaseModel):
    ruc: str = Field(min_length=13, max_length=13)
    razon_social: str = Field(min_length=2, max_length=120)
    nombre_comercial: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    contacto: str | None = Field(default=None, max_length=80)
    condicion_pago: str = Field(default="CONTADO", pattern=r"^(CONTADO|CREDITO_[1-9][0-9]*_DIAS)$")
    correo: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=255)


class SupplierUpdate(BaseModel):
    razon_social: str | None = Field(default=None, min_length=2, max_length=120)
    nombre_comercial: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    contacto: str | None = Field(default=None, max_length=80)
    condicion_pago: str | None = Field(default=None, pattern=r"^(CONTADO|CREDITO_[1-9][0-9]*_DIAS)$")
    correo: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=255)
    activo: bool | None = None


class SupplierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_proveedor: int
    ruc: str
    razon_social: str
    nombre_comercial: str | None
    telefono: str | None
    contacto: str | None
    condicion_pago: str
    correo: str | None
    direccion: str | None
    activo: bool


class PurchaseItemCreate(BaseModel):
    id_producto: int = Field(gt=0)
    cant_pedida: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    costo_unit: Decimal = Field(ge=0, max_digits=12, decimal_places=4)
    descuento: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)


class PurchaseCreate(BaseModel):
    id_proveedor: int = Field(gt=0)
    numero_factura: str = Field(min_length=1, max_length=40)
    fecha_compra: date
    observacion: str | None = Field(default=None, max_length=500)
    detalles: list[PurchaseItemCreate] = Field(min_length=1)


class PurchaseDetailRead(BaseModel):
    id_det_compra: int
    id_producto: int
    nombre_producto: str
    cant_pedida: Decimal
    cant_recibida: Decimal
    costo_unit: Decimal
    descuento: Decimal
    subtotal: Decimal
    alerta_variacion_costo: bool = False


class PurchaseRead(BaseModel):
    id_compra: int
    id_proveedor: int
    razon_social_proveedor: str
    id_usuario: int
    numero_factura: str
    fecha_compra: date
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    estado: str
    observacion: str | None
    detalles: list[PurchaseDetailRead]


class ReceiveItem(BaseModel):
    id_det_compra: int = Field(gt=0)
    cantidad_recibida: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    numero_lote: str = Field(min_length=1, max_length=30)
    fecha_caducidad: date | None = None
    ubicacion: str = Field(default="BODEGA", max_length=30)


class ReceivePurchase(BaseModel):
    items: list[ReceiveItem] = Field(min_length=1)


class PurchaseCancel(BaseModel):
    motivo: str = Field(min_length=5, max_length=250)
