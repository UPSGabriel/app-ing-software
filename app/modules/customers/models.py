from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Customer(Base):
    __tablename__ = "cliente"

    id_cliente: Mapped[int] = mapped_column(primary_key=True)
    # "CONSUMIDOR_FINAL" is a valid internal document type and needs 16 chars.
    tipo_doc: Mapped[str] = mapped_column(String(20), nullable=False)
    identificacion: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    nombres_razon_social: Mapped[str] = mapped_column(String(120), nullable=False)
    telefono: Mapped[str | None] = mapped_column(String(20))
    direccion: Mapped[str | None] = mapped_column(String(180))
    correo: Mapped[str | None] = mapped_column(String(80))
    consumidor_final: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
