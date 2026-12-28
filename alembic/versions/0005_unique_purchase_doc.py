"""Enforce one purchase document number per supplier.

Revision ID: 0005_unique_purchase_doc
Revises: 0004_cancelled_sales_immutable
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_unique_purchase_doc"
down_revision = "0004_cancelled_sales_immutable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    constraints = {
        item["name"]
        for item in sa.inspect(bind).get_unique_constraints("compra")
    }
    if "uq_compra_proveedor_documento" not in constraints:
        op.create_unique_constraint(
            "uq_compra_proveedor_documento",
            "compra",
            ["id_proveedor", "numero_factura"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    constraints = {
        item["name"]
        for item in sa.inspect(bind).get_unique_constraints("compra")
    }
    if "uq_compra_proveedor_documento" in constraints:
        op.drop_constraint(
            "uq_compra_proveedor_documento",
            "compra",
            type_="unique",
        )
