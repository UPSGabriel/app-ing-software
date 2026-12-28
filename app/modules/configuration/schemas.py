from decimal import Decimal
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    cedula: str = Field(min_length=10, max_length=10)
    nombres: str = Field(min_length=3, max_length=120)
    username: str = Field(min_length=4, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    id_rol: int = Field(gt=0)


class UserUpdate(BaseModel):
    nombres: str | None = Field(default=None, min_length=3, max_length=120)
    id_rol: int | None = Field(default=None, gt=0)
    activo: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_usuario: int
    id_rol: int
    cedula: str
    nombres: str
    username: str
    activo: bool


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_rol: int
    nombre: str
    permisos_json: dict
    activo: bool


class AuthUserRead(BaseModel):
    id_usuario: int
    nombres: str
    username: str
    rol: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserRead


class GeneralParameterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_parametro: int
    ruc_local: str | None
    nombre_comercial: str
    direccion_local: str | None
    telefono_local: str | None
    tasa_iva: Decimal
    max_desc_cajero: Decimal
    dias_alerta_caducidad: int
    secuencial_ticket: int
    mensaje_pie_ticket: str | None


class GeneralParameterUpdate(BaseModel):
    ruc_local: str | None = Field(default=None, max_length=13)
    nombre_comercial: str = Field(min_length=2, max_length=120)
    direccion_local: str | None = Field(default=None, max_length=255)
    telefono_local: str | None = Field(default=None, max_length=30)
    tasa_iva: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    max_desc_cajero: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    dias_alerta_caducidad: int = Field(ge=0, le=365)
    mensaje_pie_ticket: str | None = Field(default=None, max_length=180)


class AuditLogRead(BaseModel):
    id_auditoria: int
    id_usuario: int
    username: str
    nombres: str
    fecha_hora: datetime
    entidad: str
    accion: str
    valor_anterior: Any | None
    valor_nuevo: Any | None
    motivo: str | None
