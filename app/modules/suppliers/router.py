from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions
from app.db.session import get_db
from app.modules.suppliers.schemas import PurchaseCancel, PurchaseCreate, PurchaseRead, ReceivePurchase, SupplierCreate, SupplierRead, SupplierUpdate
from app.modules.suppliers.service import PurchaseService, SupplierService

router = APIRouter(tags=["Proveedores y compras"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/suppliers", response_model=list[SupplierRead], summary="Listar proveedores")
def list_suppliers(db: DbSession, _: Annotated[object, Depends(require_permissions("suppliers:read"))], offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return SupplierService(db).list(offset, limit)


@router.post("/suppliers", response_model=SupplierRead, status_code=status.HTTP_201_CREATED, summary="Registrar proveedor")
def create_supplier(payload: SupplierCreate, db: DbSession, actor=Depends(require_permissions("suppliers:write"))):
    return SupplierService(db).create(payload, actor.id_usuario)


@router.patch("/suppliers/{supplier_id}", response_model=SupplierRead, summary="Actualizar o inactivar proveedor")
def update_supplier(supplier_id: int, payload: SupplierUpdate, db: DbSession, actor=Depends(require_permissions("suppliers:write"))):
    return SupplierService(db).update(supplier_id, payload, actor.id_usuario)


@router.get("/purchases", response_model=list[PurchaseRead], summary="Consultar historial de compras con filtros")
def list_purchases(
    db: DbSession,
    _: Annotated[object, Depends(require_permissions("purchases:read"))],
    supplier_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    product_id: int | None = None,
    status: str | None = Query(default=None, pattern=r"^(PEDIDO|RECIBIDA_PARCIAL|COMPLETADA|ANULADA)$"),
    document: str | None = Query(default=None, min_length=1, max_length=40),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
):
    return PurchaseService(db).list(supplier_id, start_date, end_date, product_id, status, document, offset, limit)


@router.get("/purchases/{purchase_id}", response_model=PurchaseRead, summary="Consultar detalle de compra")
def get_purchase(purchase_id: int, db: DbSession, _: Annotated[object, Depends(require_permissions("purchases:read"))]):
    return PurchaseService(db).get(purchase_id)


@router.post("/purchases", response_model=PurchaseRead, status_code=status.HTTP_201_CREATED, summary="Registrar pedido o factura de compra")
def create_purchase(payload: PurchaseCreate, db: DbSession, actor=Depends(require_permissions("purchases:write"))):
    return PurchaseService(db).create(payload, actor.id_usuario)


@router.post("/purchases/{purchase_id}/cancel", response_model=PurchaseRead, summary="Anular pedido pendiente o recepción parcial")
def cancel_purchase(purchase_id: int, payload: PurchaseCancel, db: DbSession, actor=Depends(require_permissions("purchases:write"))):
    return PurchaseService(db).cancel(purchase_id, payload.motivo, actor.id_usuario)


@router.post("/purchases/{purchase_id}/receive", response_model=PurchaseRead, summary="Registrar recepción parcial o completa")
def receive_purchase(purchase_id: int, payload: ReceivePurchase, db: DbSession, actor=Depends(require_permissions("purchases:write"))):
    return PurchaseService(db).receive(purchase_id, payload, actor.id_usuario)
