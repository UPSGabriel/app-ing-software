import pytest

from app.core.validators import validate_ecuadorian_cedula, validate_ecuadorian_ruc


def test_valid_ecuadorian_cedula_is_accepted() -> None:
    assert validate_ecuadorian_cedula("0102030400")


@pytest.mark.parametrize(
    "value",
    [
        "010203040x",  # non-numeric
        "010203040",   # wrong length
        "0002030400",  # invalid province
        "0162030400",  # invalid third digit
        "0102030405",  # invalid check digit
    ],
)
def test_invalid_ecuadorian_cedula_is_rejected(value: str) -> None:
    assert not validate_ecuadorian_cedula(value)


@pytest.mark.parametrize(
    "value",
    [
        "0102030400001",  # natural person
        "1760001550001",  # public entity
        "1790016919001",  # private entity
    ],
)
def test_valid_ecuadorian_ruc_types_are_accepted(value: str) -> None:
    assert validate_ecuadorian_ruc(value)


@pytest.mark.parametrize(
    "value",
    [
        "123",              # wrong length
        "abcdefghijklm",    # non-numeric
        "0102030400002",    # establishment code is not 001
        "1760001560001",    # invalid public-entity check digit
        "1790016918001",    # invalid private-entity check digit
        "1771234567001",    # unsupported third digit
    ],
)
def test_invalid_ecuadorian_ruc_is_rejected(value: str) -> None:
    assert not validate_ecuadorian_ruc(value)
