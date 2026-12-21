from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions, require_roles
from app.db.session import get_db
from app.modules.inventory.schemas import InventoryAdjustmentCreate, InventoryAlertRead, InventoryMovementRead
from app.modules.inventory.service import InventoryService

router = APIRouter(prefix="/inventory", tags=["Inventario"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/movements", response_model=list[InventoryMovementRead], summary="Consultar movimientos de inventario")
def list_movements(db: DbSession, _: Annotated[object, Depends(require_permissions("inventory:read"))], product_id: int | None = None, offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return InventoryService(db).movements(product_id, offset, limit)


@router.get("/alerts", response_model=list[InventoryAlertRead], summary="Consultar alertas de stock y caducidad")
def list_alerts(db: DbSession, _: Annotated[object, Depends(require_permissions("inventory:read"))]):
    return InventoryService(db).alerts()


@router.post("/adjustments", summary="Registrar ajuste o merma con autorización de administrador")
def create_adjustment(payload: InventoryAdjustmentCreate, db: DbSession, actor=Depends(require_roles("ADMINISTRADOR"))):
    return InventoryService(db).adjust(payload, actor.id_usuario)
