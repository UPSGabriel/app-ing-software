"""Make cancelled draft sales and their details immutable.

Revision ID: 0004_cancelled_sales_immutable
Revises: 0003_sale_cost_and_lot_constraints
"""
from alembic import op

revision = "0004_cancelled_sales_immutable"
down_revision = "0003_sale_cost_and_lot_constraints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE OR REPLACE FUNCTION sgm_protect_sale_history()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Los comprobantes de venta no se pueden eliminar.';
        END IF;
        IF OLD.estado IN ('CONFIRMADA', 'ANULADA', 'CANCELADA') THEN
            IF OLD.estado = 'CONFIRMADA'
               AND NEW.estado = 'ANULADA'
               AND (to_jsonb(NEW) - 'estado') = (to_jsonb(OLD) - 'estado') THEN
                RETURN NEW;
            END IF;
            RAISE EXCEPTION 'Una venta confirmada, anulada o cancelada es inmutable.';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)

    op.execute("""
    CREATE OR REPLACE FUNCTION sgm_protect_sale_detail_history()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        sale_status VARCHAR(15);
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Los detalles de venta no se pueden eliminar.';
        END IF;
        SELECT estado INTO sale_status FROM venta WHERE id_venta = OLD.id_venta;
        IF sale_status IN ('CONFIRMADA', 'ANULADA', 'CANCELADA') THEN
            RAISE EXCEPTION 'Los detalles de una venta confirmada, anulada o cancelada son inmutables.';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)


def downgrade() -> None:
    op.execute("""
    CREATE OR REPLACE FUNCTION sgm_protect_sale_history()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Los comprobantes de venta no se pueden eliminar.';
        END IF;
        IF OLD.estado IN ('CONFIRMADA', 'ANULADA') THEN
            IF OLD.estado = 'CONFIRMADA'
               AND NEW.estado = 'ANULADA'
               AND (to_jsonb(NEW) - 'estado') = (to_jsonb(OLD) - 'estado') THEN
                RETURN NEW;
            END IF;
            RAISE EXCEPTION 'Un comprobante confirmado solo puede pasar a ANULADA sin alterar sus datos.';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)

    op.execute("""
    CREATE OR REPLACE FUNCTION sgm_protect_sale_detail_history()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        sale_status VARCHAR(15);
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Los detalles de venta no se pueden eliminar.';
        END IF;
        SELECT estado INTO sale_status FROM venta WHERE id_venta = OLD.id_venta;
        IF sale_status IN ('CONFIRMADA', 'ANULADA') THEN
            RAISE EXCEPTION 'Los detalles de una venta confirmada o anulada son inmutables.';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)
