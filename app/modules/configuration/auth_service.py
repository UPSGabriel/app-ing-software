from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.modules.configuration.models import Role, User, UserSession
from app.modules.configuration.schemas import AuthUserRead, TokenRead


class AuthenticationService:
    MAX_FAILED_ATTEMPTS = 5
    LOCK_MINUTES = 10

    def __init__(self, db: Session) -> None:
        self.db = db

    def login(self, username: str, password: str) -> TokenRead:
        user = self.db.scalar(
            select(User).where(User.username == username.strip().lower()).with_for_update()
        )
        now = datetime.now(timezone.utc)
        invalid = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        if user is None or not user.activo:
            raise invalid
        if user.bloqueado_hasta is not None:
            blocked_until = user.bloqueado_hasta
            if blocked_until.tzinfo is None:
                blocked_until = blocked_until.replace(tzinfo=timezone.utc)
            if blocked_until > now:
                raise HTTPException(status_code=423, detail="Cuenta bloqueada temporalmente. Intente más tarde.")
            user.intentos_fallidos = 0
            user.bloqueado_hasta = None
        if not verify_password(password, user.password_hash):
            user.intentos_fallidos += 1
            if user.intentos_fallidos >= self.MAX_FAILED_ATTEMPTS:
                user.bloqueado_hasta = now + timedelta(minutes=self.LOCK_MINUTES)
                user.intentos_fallidos = 0
            self.db.commit()
            raise invalid
        role = self.db.get(Role, user.id_rol)
        if role is None or not role.activo:
            raise invalid
        user.intentos_fallidos = 0
        user.bloqueado_hasta = None
        user.ultima_actividad = now
        token, jti, expires_at = create_access_token(user.id_usuario, role.nombre)
        self.db.add(UserSession(id_usuario=user.id_usuario, jti=jti, ultima_actividad=now, expira_en=expires_at))
        self.db.commit()
        return TokenRead(access_token=token, user=AuthUserRead(id_usuario=user.id_usuario, nombres=user.nombres, username=user.username, rol=role.nombre))
