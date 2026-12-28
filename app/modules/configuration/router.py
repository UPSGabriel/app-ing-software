from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, oauth2_scheme, require_permissions
from app.db.session import get_db
from app.modules.configuration.audit_service import AuditService
from app.modules.configuration.auth_service import AuthenticationService
from app.modules.configuration.models import Role
from app.modules.configuration.schemas import AuditLogRead, GeneralParameterRead, GeneralParameterUpdate, RoleRead, TokenRead, UserCreate, UserRead, UserUpdate
from app.modules.configuration.service import ConfigurationService
from app.modules.sales.auth_service import revoke_access_token

router = APIRouter(tags=["Configuración y seguridad"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/auth/login", response_model=TokenRead, summary="Iniciar sesión")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    return AuthenticationService(db).login(form.username, form.password)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión")
def logout(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession):
    revoke_access_token(db, token)


@router.get("/auth/me", summary="Consultar sesión actual")
def current_session(db: DbSession, user=Depends(get_current_user)):
    role = db.get(Role, user.id_rol)
    return {"id_usuario": user.id_usuario, "nombres": user.nombres, "username": user.username, "rol": role.nombre}


@router.get("/audit", response_model=list[AuditLogRead], summary="Consultar auditoría inmutable")
def list_audit(
    db: DbSession,
    _: Annotated[object, Depends(require_permissions("audit:read"))],
    entity: str | None = Query(default=None, min_length=1, max_length=60),
    action: str | None = Query(default=None, min_length=1, max_length=40),
    user_id: int | None = Query(default=None, gt=0),
    start_date: date | None = None,
    end_date: date | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
):
    return AuditService(db).list(entity, action, user_id, start_date, end_date, offset, limit)


@router.get("/users", response_model=list[UserRead], summary="Listar usuarios")
def list_users(db: DbSession, _: Annotated[object, Depends(require_permissions("users:read"))], offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return ConfigurationService(db).list_users(offset, limit)


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED, summary="Crear usuario")
def create_user(payload: UserCreate, db: DbSession, actor=Depends(require_permissions("users:write"))):
    return ConfigurationService(db).create_user(payload, actor.id_usuario)


@router.patch("/users/{user_id}", response_model=UserRead, summary="Actualizar o inactivar usuario")
def update_user(user_id: int, payload: UserUpdate, db: DbSession, actor=Depends(require_permissions("users:write"))):
    return ConfigurationService(db).update_user(user_id, payload, actor.id_usuario)


@router.get("/roles", response_model=list[RoleRead], summary="Listar roles")
def list_roles(db: DbSession, _: Annotated[object, Depends(require_permissions("users:read"))]):
    return ConfigurationService(db).list_roles()


@router.get("/parameters", response_model=GeneralParameterRead, summary="Consultar parámetros generales")
def get_parameters(db: DbSession, _: Annotated[object, Depends(require_permissions("settings:read"))]):
    return ConfigurationService(db).get_parameters()


@router.put("/parameters", response_model=GeneralParameterRead, summary="Actualizar parámetros generales")
def update_parameters(payload: GeneralParameterUpdate, db: DbSession, actor=Depends(require_permissions("settings:write"))):
    return ConfigurationService(db).update_parameters(payload, actor.id_usuario)
