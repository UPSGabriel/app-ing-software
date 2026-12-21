from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password, password_hash)
    except Exception:
        return False


def create_access_token(user_id: int, role_name: str, expires_minutes: int | None = None) -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    jti = str(uuid4())
    payload = {"sub": str(user_id), "role": role_name, "jti": jti, "iat": now, "exp": expires_at}
    token = jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm="HS256")
    return token, jti, expires_at
