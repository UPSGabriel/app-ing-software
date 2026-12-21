from collections.abc import Callable
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.modules.configuration.models import Role, User, UserSession

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="La sesión no es válida o ha expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key.get_secret_value(), algorithms=["HS256"])
        user_id = int(payload.get("sub", "0"))
        jti = payload.get("jti")
        if not user_id or not jti:
            raise credentials_error
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_error

    user = db.get(User, user_id)
    session = db.scalar(select(UserSession).where(UserSession.jti == jti))
    if user is None or session is None or session.id_usuario != user_id or not user.activo or session.revocada_en is not None:
        raise credentials_error

    now = datetime.now(timezone.utc)
    expires_at = session.expira_en
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        session.revocada_en = now
        db.commit()
        raise credentials_error

    role = db.get(Role, user.id_rol)
    if role is None or not role.activo:
        raise credentials_error
    if role.nombre == "ADMINISTRADOR":
        last_activity = session.ultima_actividad
        if last_activity.tzinfo is None:
            last_activity = last_activity.replace(tzinfo=timezone.utc)
        if now - last_activity > timedelta(minutes=settings.admin_idle_timeout_minutes):
            session.revocada_en = now
            db.commit()
            raise HTTPException(status_code=401, detail="Sesión administrativa cerrada por inactividad.")

    session.ultima_actividad = now
    user.ultima_actividad = now
    db.commit()
    return user


def require_roles(*allowed_roles: str) -> Callable:
    def dependency(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        role = db.get(Role, user.id_rol)
        if role is None or role.nombre not in allowed_roles:
            raise HTTPException(status_code=403, detail="No tiene permisos para realizar esta operación.")
        return user
    return dependency


def require_permissions(*required_permissions: str) -> Callable:
    def dependency(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        role = db.get(Role, user.id_rol)
        if role is None or not role.activo:
            raise HTTPException(status_code=403, detail="El rol no está habilitado.")
        if role.nombre == "ADMINISTRADOR":
            return user
        granted = set((role.permisos_json or {}).get("permissions", []))
        if not set(required_permissions).issubset(granted):
            raise HTTPException(status_code=403, detail="No tiene permisos para realizar esta operación.")
        return user
    return dependency
