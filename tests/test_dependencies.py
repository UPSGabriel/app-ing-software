from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.dependencies import get_current_user, require_permissions, require_roles
from app.core.security import create_access_token
from app.modules.configuration.models import Role, User, UserSession


def _seed_identity(db, role_name: str, permissions: list[str] | None = None) -> User:
    suffix = uuid4().hex[:8]
    role = Role(
        nombre=role_name,
        permisos_json={"permissions": permissions or []},
        activo=True,
    )
    db.add(role)
    db.flush()

    user = User(
        id_rol=role.id_rol,
        cedula=f"99{uuid4().int % 10**8:08d}",
        nombres="Usuario de prueba",
        username=f"test_{suffix}",
        password_hash="hash-no-utilizado-en-esta-prueba",
        activo=True,
    )
    db.add(user)
    db.flush()
    return user


def _create_session(
    db,
    user: User,
    role_name: str,
    *,
    expires_at: datetime | None = None,
    last_activity: datetime | None = None,
) -> tuple[str, UserSession]:
    token, jti, token_expiration = create_access_token(
        user.id_usuario,
        role_name,
        expires_minutes=60,
    )
    session = UserSession(
        id_usuario=user.id_usuario,
        jti=jti,
        expira_en=expires_at or token_expiration,
        ultima_actividad=last_activity or datetime.now(timezone.utc),
    )
    db.add(session)
    db.commit()
    return token, session


def test_get_current_user_returns_active_user_and_updates_activity(db_session) -> None:
    user = _seed_identity(db_session, "CAJERO")
    token, session = _create_session(db_session, user, "CAJERO")

    result = get_current_user(token=token, db=db_session)

    assert result.id_usuario == user.id_usuario
    db_session.refresh(session)
    assert session.revocada_en is None
    assert session.ultima_actividad is not None


def test_get_current_user_rejects_invalid_token(db_session) -> None:
    with pytest.raises(HTTPException) as error:
        get_current_user(token="token-invalido", db=db_session)

    assert error.value.status_code == 401


def test_get_current_user_revokes_expired_session(db_session) -> None:
    user = _seed_identity(db_session, "CAJERO")
    expired_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    token, session = _create_session(
        db_session,
        user,
        "CAJERO",
        expires_at=expired_at,
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(token=token, db=db_session)

    assert error.value.status_code == 401
    db_session.refresh(session)
    assert session.revocada_en is not None


def test_admin_session_is_revoked_after_idle_timeout(db_session) -> None:
    user = _seed_identity(db_session, "ADMINISTRADOR")
    old_activity = datetime.now(timezone.utc) - timedelta(
        minutes=settings.admin_idle_timeout_minutes + 1
    )
    token, session = _create_session(
        db_session,
        user,
        "ADMINISTRADOR",
        last_activity=old_activity,
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(token=token, db=db_session)

    assert error.value.status_code == 401
    assert "inactividad" in error.value.detail
    db_session.refresh(session)
    assert session.revocada_en is not None


def test_role_dependency_allows_only_configured_roles(db_session) -> None:
    user = _seed_identity(db_session, "CAJERO")

    assert require_roles("CAJERO")(user=user, db=db_session) is user

    with pytest.raises(HTTPException) as error:
        require_roles("ADMINISTRADOR")(user=user, db=db_session)

    assert error.value.status_code == 403


def test_permission_dependency_checks_grants_and_admin_bypass(db_session) -> None:
    cashier = _seed_identity(db_session, "CAJERO", ["ventas:leer"])
    administrator = _seed_identity(db_session, "ADMINISTRADOR")

    assert require_permissions("ventas:leer")(user=cashier, db=db_session) is cashier
    assert require_permissions("ventas:crear")(user=administrator, db=db_session) is administrator

    with pytest.raises(HTTPException) as error:
        require_permissions("ventas:crear")(user=cashier, db=db_session)

    assert error.value.status_code == 403
