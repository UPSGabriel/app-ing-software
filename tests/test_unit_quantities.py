from decimal import Decimal

import pytest

from app.core.exceptions import BusinessRuleError
from app.core.quantities import validate_quantity_for_unit


def test_unit_products_require_integer_quantities() -> None:
    assert validate_quantity_for_unit(Decimal("3.000"), "unidad") == Decimal("3.000")
    with pytest.raises(BusinessRuleError):
        validate_quantity_for_unit(Decimal("1.250"), "unidad")


@pytest.mark.parametrize("unit", ["kg", "litro"])
def test_weight_and_volume_allow_fractional_quantities(unit: str) -> None:
    assert validate_quantity_for_unit(Decimal("1.250"), unit) == Decimal("1.250")
