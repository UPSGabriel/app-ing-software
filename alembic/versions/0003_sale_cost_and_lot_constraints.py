"""Add sale-time cost and stronger uniqueness constraints.

Revision ID: 0003_sale_cost_and_lot_constraints
Revises: 0002_immutable_history
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_sale_cost_and_lot_constraints"
down_revision = "0002_immutable_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "detalle_venta",
        sa.Column("costo_unit_snapshot", sa.Numeric(12, 4), server_default="0.0000", nullable=False),
    )
    op.execute("""
        UPDATE detalle_venta AS detail
        SET costo_unit_snapshot = product.costo_unit
        FROM producto AS product
        WHERE detail.id_producto = product.id_producto
    """)
    op.create_index(
        "uq_caja_turno_abierto_por_usuario",
        "caja_turno",
        ["id_usuario"],
        unique=True,
        postgresql_where=sa.text("estado = 'ABIERTO'"),
    )
    op.create_unique_constraint(
        "uq_lote_producto_numero",
        "lote_inventario",
        ["id_producto", "numero_lote"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_lote_producto_numero", "lote_inventario", type_="unique")
    op.drop_index("uq_caja_turno_abierto_por_usuario", table_name="caja_turno")
    op.drop_column("detalle_venta", "costo_unit_snapshot")
