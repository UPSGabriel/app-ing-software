import jwt

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password


def test_password_hash_verification_accepts_only_the_original_password() -> None:
    password = "Prueba-SGM-2026!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("Otra-clave-incorrecta", password_hash)
    assert not verify_password(password, "hash-invalido")


def test_access_token_contains_expected_identity_and_expiration_claims() -> None:
    token, jti, expires_at = create_access_token(17, "CAJERO", expires_minutes=15)
    payload = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=["HS256"],
    )

    assert payload["sub"] == "17"
    assert payload["role"] == "CAJERO"
    assert payload["jti"] == jti
    assert payload["exp"] > payload["iat"]
    assert expires_at.tzinfo is not None
