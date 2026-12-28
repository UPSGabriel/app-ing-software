"""Add the address field to customer records.

Revision ID: 0006_customer_address
Revises: 0005_unique_purchase_doc
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_customer_address"
down_revision = "0005_unique_purchase_doc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {item["name"] for item in sa.inspect(op.get_bind()).get_columns("cliente")}
    if "direccion" not in columns:
        op.add_column("cliente", sa.Column("direccion", sa.String(length=180), nullable=True))


def downgrade() -> None:
    columns = {item["name"] for item in sa.inspect(op.get_bind()).get_columns("cliente")}
    if "direccion" in columns:
        op.drop_column("cliente", "direccion")
