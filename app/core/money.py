from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")
THREE_PLACES = Decimal("0.001")


def money(value: Decimal | str | int) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def quantity(value: Decimal | str | int) -> Decimal:
    return Decimal(str(value)).quantize(THREE_PLACES, rounding=ROUND_HALF_UP)


def unit_cost(value: Decimal | str | int) -> Decimal:
    return Decimal(str(value)).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)
