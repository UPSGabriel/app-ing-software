from decimal import Decimal

from app.core.exceptions import BusinessRuleError


def validate_quantity_for_unit(amount: Decimal, unit: str, field_name: str = "cantidad") -> Decimal:
    """Whole units must be integers; weight and volume may be fractional."""
    if unit == "unidad" and amount != amount.to_integral_value():
        raise BusinessRuleError(f"La {field_name} de un producto por unidad debe ser un número entero.")
    return amount
