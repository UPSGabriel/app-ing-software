from datetime import datetime, timezone

import jwt
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.configuration.models import UserSession


def revoke_access_token(db: Session, token: str) -> None:
    try:
        payload = jwt.decode(token, settings.secret_key.get_secret_value(), algorithms=["HS256"])
        jti = payload.get("jti")
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="El token no es válido.") from exc
    session = db.scalar(select(UserSession).where(UserSession.jti == jti))
    if session is None:
        raise HTTPException(status_code=401, detail="La sesión no existe.")
    if session.revocada_en is None:
        session.revocada_en = datetime.now(timezone.utc)
        db.commit()
