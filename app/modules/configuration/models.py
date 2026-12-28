from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Integer, Numeric, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSONType = JSON().with_variant(JSONB, "postgresql")
BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Role(Base):
    __tablename__ = "rol"

    id_rol: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    permisos_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class User(Base):
    __tablename__ = "usuario"

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_rol: Mapped[int] = mapped_column(ForeignKey("rol.id_rol", ondelete="RESTRICT"), nullable=False)
    cedula: Mapped[str] = mapped_column(String(13), unique=True, nullable=False, index=True)
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    username: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    intentos_fallidos: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ultima_actividad: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserSession(Base):
    __tablename__ = "sesion_usuario"

    id_sesion: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False, index=True)
    jti: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, index=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ultima_actividad: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revocada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    __tablename__ = "auditoria"

    id_auditoria: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario", ondelete="RESTRICT"), nullable=False, index=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    entidad: Mapped[str] = mapped_column(String(60), nullable=False)
    accion: Mapped[str] = mapped_column(String(40), nullable=False)
    valor_anterior: Mapped[str | None] = mapped_column(Text)
    valor_nuevo: Mapped[str | None] = mapped_column(Text)
    motivo: Mapped[str | None] = mapped_column(String(250))


class GeneralParameter(Base):
    __tablename__ = "parametro_general"

    id_parametro: Mapped[int] = mapped_column(Integer, primary_key=True)
    ruc_local: Mapped[str | None] = mapped_column(String(13))
    nombre_comercial: Mapped[str] = mapped_column(String(120), default="Minimercado", nullable=False)
    direccion_local: Mapped[str | None] = mapped_column(String(255))
    telefono_local: Mapped[str | None] = mapped_column(String(30))
    tasa_iva: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("15.00"), nullable=False)
    max_desc_cajero: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("5.00"), nullable=False)
    dias_alerta_caducidad: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    secuencial_ticket: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    mensaje_pie_ticket: Mapped[str | None] = mapped_column(String(180))
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
