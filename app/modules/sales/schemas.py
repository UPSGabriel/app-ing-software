from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class SaleItemCreate(BaseModel):
    id_producto: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class SaleCreate(BaseModel):
    id_cliente: int | None = Field(default=None, gt=0)
    items: list[SaleItemCreate] = Field(min_length=1)
    descuento_manual_pct: Decimal = Field(default=Decimal("0.00"), ge=0, le=100, max_digits=5, decimal_places=2)
    admin_username: str | None = None
    admin_password: str | None = None
    nota_espera: str | None = Field(default=None, max_length=120)


class SaleSuspend(BaseModel):
    nota: str | None = Field(default=None, max_length=120)


class PaymentCreate(BaseModel):
    medio_pago: str = Field(pattern=r"^(EFECTIVO|TARJETA|TRANSFERENCIA)$")
    monto: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    referencia: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def require_reference_for_non_cash(self):
        if self.medio_pago in {"TARJETA", "TRANSFERENCIA"} and not self.referencia:
            raise ValueError("Tarjeta y transferencia requieren número de referencia.")
        return self


class SaleConfirm(BaseModel):
    pagos: list[PaymentCreate] = Field(min_length=1)


class SaleVoid(BaseModel):
    motivo: str = Field(min_length=5, max_length=250)


class PromotionProductCreate(BaseModel):
    id_producto: int = Field(gt=0)
    cant_minima: Decimal = Field(default=Decimal("1.000"), gt=0, max_digits=12, decimal_places=3)


class PromotionCreate(BaseModel):
    nombre: str = Field(min_length=3, max_length=80)
    tipo: str = Field(pattern=r"^(PORCENTAJE|2X1|3X2|COMBO)$")
    valor_descuento: Decimal = Field(ge=0, max_digits=12, decimal_places=4)
    fecha_inicio: date
    fecha_fin: date
    productos: list[PromotionProductCreate] = Field(min_length=1)


class PromotionRead(BaseModel):
    id_promocion: int
    nombre: str
    tipo: str
    valor_descuento: Decimal
    fecha_inicio: date
    fecha_fin: date
    activa: bool


class SaleDetailRead(BaseModel):
    id_det_venta: int
    id_producto: int
    codigo_barras: str
    nombre_producto: str
    cantidad: Decimal
    precio_unit: Decimal
    descuento: Decimal
    subtotal: Decimal
    tarifa_iva: Decimal


class PaymentRead(BaseModel):
    id_pago: int
    medio_pago: str
    monto: Decimal
    vuelto: Decimal
    referencia: str | None


class SaleRead(BaseModel):
    id_venta: int
    id_turno: int
    id_usuario: int
    id_cliente: int
    num_secuencial: str
    fecha_hora: datetime
    subtotal_0: Decimal
    subtotal_iva: Decimal
    total_iva: Decimal
    total_pagar: Decimal
    descuento_manual: Decimal
    estado: str
    nota_espera: str | None
    detalles: list[SaleDetailRead]
    pagos: list[PaymentRead]
