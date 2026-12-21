"""Allow the CONSUMIDOR_FINAL customer document type.

Revision ID: 0007_customer_document_type_length
Revises: 0006_customer_address
"""
from alembic import op
import sqlalchemy as sa


revision = "0007_customer_document_type_length"
down_revision = "0006_customer_address"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {
        column["name"]: column
        for column in sa.inspect(op.get_bind()).get_columns("cliente")
    }
    if "tipo_doc" not in columns:
        raise RuntimeError("No existe la columna cliente.tipo_doc.")

    current_type = columns["tipo_doc"]["type"]
    current_length = getattr(current_type, "length", None)
    if current_length is not None and current_length < 20:
        op.alter_column(
            "cliente",
            "tipo_doc",
            existing_type=current_type,
            type_=sa.String(length=20),
            existing_nullable=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    max_length = bind.execute(
        sa.text("SELECT COALESCE(MAX(char_length(tipo_doc)), 0) FROM cliente")
    ).scalar_one()
    if max_length > 15:
        raise RuntimeError(
            "No se puede reducir cliente.tipo_doc a 15 caracteres: "
            "existen valores que requieren más espacio."
        )

    columns = {
        column["name"]: column
        for column in sa.inspect(bind).get_columns("cliente")
    }
    current_type = columns["tipo_doc"]["type"]
    current_length = getattr(current_type, "length", None)
    if current_length is None or current_length > 15:
        op.alter_column(
            "cliente",
            "tipo_doc",
            existing_type=current_type,
            type_=sa.String(length=15),
            existing_nullable=False,
        )
