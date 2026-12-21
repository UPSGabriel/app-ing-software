from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions
from app.db.session import get_db
from app.modules.cash.schemas import CashCloseCreate, CashMovementCreate, CashMovementRead, CashOpenCreate, CashShiftRead
from app.modules.cash.service import CashService

router = APIRouter(prefix="/cash", tags=["Caja"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/shifts/open", response_model=CashShiftRead, status_code=status.HTTP_201_CREATED, summary="Abrir turno de caja")
def open_shift(payload: CashOpenCreate, db: DbSession, actor=Depends(require_permissions("cash:write"))):
    return CashService(db).open_shift(payload, actor.id_usuario)


@router.get("/shifts/current", response_model=CashShiftRead, summary="Consultar turno abierto del usuario")
def current_shift(db: DbSession, actor=Depends(require_permissions("cash:read"))):
    return CashService(db).current_shift(actor.id_usuario)


@router.get("/shifts", response_model=list[CashShiftRead], summary="Listar turnos de caja")
def list_shifts(db: DbSession, actor=Depends(require_permissions("cash:read")), offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return CashService(db).list_shifts(offset, limit, actor.id_usuario)


@router.post("/shifts/{shift_id}/movements", response_model=CashMovementRead, status_code=status.HTTP_201_CREATED, summary="Registrar ingreso o egreso menor")
def add_movement(shift_id: int, payload: CashMovementCreate, db: DbSession, actor=Depends(require_permissions("cash:write"))):
    return CashService(db).add_movement(shift_id, payload, actor.id_usuario)


@router.post("/shifts/{shift_id}/close", summary="Realizar arqueo y cierre de caja")
def close_shift(shift_id: int, payload: CashCloseCreate, db: DbSession, actor=Depends(require_permissions("cash:write"))):
    return CashService(db).close_shift(shift_id, payload, actor.id_usuario)
