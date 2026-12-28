"""Protect audit and operational history from modification.

Revision ID: 0002_immutable_history
Revises: 0001_initial_schema
"""
from alembic import op

revision = "0002_immutable_history"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE OR REPLACE FUNCTION sgm_reject_append_only_mutation()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    BEGIN
        RAISE EXCEPTION 'La tabla % es de solo inserción; no se permiten modificaciones ni eliminaciones.', TG_TABLE_NAME;
    END;
    $$;
    """)

    for table_name, trigger_name in [
        ("auditoria", "trg_auditoria_immutable"),
        ("movimiento_inventario", "trg_movimiento_inventario_immutable"),
        ("movimiento_caja", "trg_movimiento_caja_immutable"),
        ("pago", "trg_pago_immutable"),
    ]:
        op.execute(f"""
        CREATE TRIGGER {trigger_name}
        BEFORE UPDATE OR DELETE ON {table_name}
        FOR EACH ROW EXECUTE FUNCTION sgm_reject_append_only_mutation();
        """)

    op.execute("""
    CREATE OR REPLACE FUNCTION sgm_protect_closed_cash_shift()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Los turnos de caja no se pueden eliminar.';
        END IF;
        IF OLD.estado = 'CERRADO' THEN
            RAISE EXCEPTION 'Un turno de caja cerrado es inmutable.';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)
    op.execute("""
    CREATE TRIGGER trg_caja_turno_immutable_after_close
    BEFORE UPDATE OR DELETE ON caja_turno
    FOR EACH ROW EXECUTE FUNCTION sgm_protect_closed_cash_shift();
    """)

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
    CREATE TRIGGER trg_venta_history_protection
    BEFORE UPDATE OR DELETE ON venta
    FOR EACH ROW EXECUTE FUNCTION sgm_protect_sale_history();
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
    op.execute("""
    CREATE TRIGGER trg_detalle_venta_history_protection
    BEFORE UPDATE OR DELETE ON detalle_venta
    FOR EACH ROW EXECUTE FUNCTION sgm_protect_sale_detail_history();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_detalle_venta_history_protection ON detalle_venta;")
    op.execute("DROP FUNCTION IF EXISTS sgm_protect_sale_detail_history();")
    op.execute("DROP TRIGGER IF EXISTS trg_venta_history_protection ON venta;")
    op.execute("DROP FUNCTION IF EXISTS sgm_protect_sale_history();")
    op.execute("DROP TRIGGER IF EXISTS trg_caja_turno_immutable_after_close ON caja_turno;")
    op.execute("DROP FUNCTION IF EXISTS sgm_protect_closed_cash_shift();")
    for table_name, trigger_name in [
        ("pago", "trg_pago_immutable"),
        ("movimiento_caja", "trg_movimiento_caja_immutable"),
        ("movimiento_inventario", "trg_movimiento_inventario_immutable"),
        ("auditoria", "trg_auditoria_immutable"),
    ]:
        op.execute(f"DROP TRIGGER IF EXISTS {trigger_name} ON {table_name};")
    op.execute("DROP FUNCTION IF EXISTS sgm_reject_append_only_mutation();")
