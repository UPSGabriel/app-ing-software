from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CustomerCreate(BaseModel):
    tipo_doc: str = Field(pattern=r"^(CEDULA|RUC|PASAPORTE)$")
    identificacion: str = Field(min_length=5, max_length=20)
    nombres_razon_social: str = Field(min_length=2, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=180)
    correo: EmailStr | None = None


class CustomerUpdate(BaseModel):
    nombres_razon_social: str | None = Field(default=None, min_length=2, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=180)
    correo: EmailStr | None = None


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_cliente: int
    tipo_doc: str
    identificacion: str
    nombres_razon_social: str
    telefono: str | None
    direccion: str | None
    correo: str | None
    consumidor_final: bool


class CustomerHistoryRead(BaseModel):
    id_cliente: int
    nombre_cliente: str
    numero_compras: int
    gasto_acumulado: Decimal
    categoria_preferida: str | None
    productos_frecuentes: list[dict]
    ventas: list[dict]
