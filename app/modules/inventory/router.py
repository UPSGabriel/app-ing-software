from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions, require_roles
from app.db.session import get_db
from app.integrations.printing import LocalEscPosPrintAgent
from app.modules.inventory.schemas import InventoryAdjustmentCreate, InventoryAlertRead, InventoryLabelBatchCreate, InventoryLabelCreate, InventoryLabelRead, InventoryMovementRead
from app.modules.inventory.service import InventoryService

router = APIRouter(prefix="/inventory", tags=["Inventario"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/movements", response_model=list[InventoryMovementRead], summary="Consultar movimientos de inventario")
def list_movements(db: DbSession, _: Annotated[object, Depends(require_permissions("inventory:read"))], product_id: int | None = None, offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return InventoryService(db).movements(product_id, offset, limit)


@router.get("/alerts", response_model=list[InventoryAlertRead], summary="Consultar alertas de stock y caducidad")
def list_alerts(db: DbSession, _: Annotated[object, Depends(require_permissions("inventory:read"))]):
    return InventoryService(db).alerts()


@router.get("/products/{product_id}/label", response_model=InventoryLabelRead, summary="Preparar etiqueta con precio final e IVA")
def get_product_label(product_id: int, db: DbSession, _: Annotated[object, Depends(require_permissions("inventory:read"))], copias: int = Query(default=1, ge=1, le=100)):
    return InventoryService(db).label_data(product_id, InventoryLabelCreate(copias=copias))


@router.post("/products/{product_id}/label/print", summary="Enviar etiqueta al agente local de impresión")
def print_product_label(product_id: int, payload: InventoryLabelCreate, db: DbSession, actor=Depends(require_permissions("inventory:write"))):
    label = InventoryService(db).label_data(product_id, payload)
    return LocalEscPosPrintAgent().send_label(label)


@router.post("/labels/batch", response_model=list[InventoryLabelRead], summary="Preparar etiquetas por selección, categoría o compra")
def get_batch_labels(payload: InventoryLabelBatchCreate, db: DbSession, _: Annotated[object, Depends(require_permissions("inventory:read"))]):
    return InventoryService(db).label_batch(payload)


@router.post("/labels/batch/print", summary="Enviar lote de etiquetas al agente local ESC/POS")
def print_batch_labels(payload: InventoryLabelBatchCreate, db: DbSession, actor=Depends(require_permissions("inventory:write"))):
    labels = InventoryService(db).label_batch(payload)
    return LocalEscPosPrintAgent().send_label_batch(labels)


@router.post("/adjustments", summary="Registrar ajuste o merma con autorización de administrador")
def create_adjustment(payload: InventoryAdjustmentCreate, db: DbSession, actor=Depends(require_roles("ADMINISTRADOR"))):
    return InventoryService(db).adjust(payload, actor.id_usuario)
