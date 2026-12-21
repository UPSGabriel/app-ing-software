from decimal import Decimal

from app.core.money import money, quantity, unit_cost
from app.core.validators import validate_ecuadorian_cedula, validate_ecuadorian_ruc
from app.db.base import Base
import app.db.models  # noqa: F401


def test_decimal_money_rounding_is_exact() -> None:
    assert money(Decimal("1.005")) == Decimal("1.01")
    assert quantity("2.3456") == Decimal("2.346")
    assert unit_cost("1.23456") == Decimal("1.2346")


def test_ecuadorian_cedula_validation() -> None:
    assert validate_ecuadorian_cedula("0102030400")
    assert not validate_ecuadorian_cedula("0102030405")
    assert not validate_ecuadorian_cedula("123")


def test_invalid_ruc_is_rejected() -> None:
    assert not validate_ecuadorian_ruc("1234567890123")


def test_sgm_schema_contains_core_tables() -> None:
    expected = {
        "rol", "usuario", "sesion_usuario", "auditoria", "parametro_general",
        "categoria", "producto", "proveedor", "compra", "detalle_compra",
        "lote_inventario", "movimiento_inventario", "promocion",
        "promocion_producto", "caja_turno", "movimiento_caja", "cliente",
        "venta", "detalle_venta", "pago",
    }
    assert expected.issubset(set(Base.metadata.tables))
