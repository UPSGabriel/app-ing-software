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
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    sale_detail_columns = {column["name"] for column in inspector.get_columns("detalle_venta")}
    if "costo_unit_snapshot" not in sale_detail_columns:
        op.add_column(
            "detalle_venta",
            sa.Column("costo_unit_snapshot", sa.Numeric(12, 4), server_default="0.0000", nullable=False),
        )
    op.execute("""
        UPDATE detalle_venta AS detail
        SET costo_unit_snapshot = product.costo_unit
        FROM producto AS product
        WHERE detail.id_producto = product.id_producto
          AND detail.costo_unit_snapshot = 0
    """)

    cash_indexes = {index["name"] for index in inspector.get_indexes("caja_turno")}
    if "uq_caja_turno_abierto_por_usuario" not in cash_indexes:
        op.create_index(
            "uq_caja_turno_abierto_por_usuario",
            "caja_turno",
            ["id_usuario"],
            unique=True,
            postgresql_where=sa.text("estado = 'ABIERTO'"),
        )

    lot_constraints = {constraint["name"] for constraint in inspector.get_unique_constraints("lote_inventario")}
    if "uq_lote_producto_numero" not in lot_constraints:
        op.create_unique_constraint(
            "uq_lote_producto_numero",
            "lote_inventario",
            ["id_producto", "numero_lote"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    lot_constraints = {constraint["name"] for constraint in inspector.get_unique_constraints("lote_inventario")}
    if "uq_lote_producto_numero" in lot_constraints:
        op.drop_constraint("uq_lote_producto_numero", "lote_inventario", type_="unique")
    cash_indexes = {index["name"] for index in inspector.get_indexes("caja_turno")}
    if "uq_caja_turno_abierto_por_usuario" in cash_indexes:
        op.drop_index("uq_caja_turno_abierto_por_usuario", table_name="caja_turno")
    sale_detail_columns = {column["name"] for column in inspector.get_columns("detalle_venta")}
    if "costo_unit_snapshot" in sale_detail_columns:
        op.drop_column("detalle_venta", "costo_unit_snapshot")
