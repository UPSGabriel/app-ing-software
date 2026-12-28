from decimal import Decimal

import pytest

from app.core.exceptions import BusinessRuleError
from app.core.quantities import validate_quantity_for_unit


def test_unit_products_require_integer_quantities() -> None:
    accepted = validate_quantity_for_unit(Decimal("3.000"), "unidad")
    assert accepted == Decimal("3.000")

    with pytest.raises(BusinessRuleError, match="número entero"):
        validate_quantity_for_unit(Decimal("1.250"), "unidad")


def test_unit_quantity_error_uses_the_field_name() -> None:
    with pytest.raises(BusinessRuleError, match="cantidad recibida"):
        validate_quantity_for_unit(
            Decimal("1.500"),
            "unidad",
            field_name="cantidad recibida",
        )


@pytest.mark.parametrize("unit", ["kg", "litro"])
@pytest.mark.parametrize("amount", [Decimal("1.250"), Decimal("0.500")])
def test_weight_and_volume_allow_fractional_quantities(unit: str, amount: Decimal) -> None:
    assert validate_quantity_for_unit(amount, unit) == amount
