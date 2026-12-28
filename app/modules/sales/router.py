from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions, require_roles
from app.db.session import get_db
from app.integrations.printing import LocalEscPosPrintAgent
from app.modules.sales.schemas import PromotionCreate, PromotionRead, SaleConfirm, SaleCreate, SaleRead, SaleSuspend, SaleVoid
from app.modules.sales.service import PromotionService, SalesService

router = APIRouter(prefix="/sales", tags=["Ventas POS"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/promotions", response_model=list[PromotionRead], summary="Listar promociones")
def list_promotions(db: DbSession, _: Annotated[object, Depends(require_permissions("sales:read"))]):
    return PromotionService(db).list()


@router.post("/promotions", response_model=PromotionRead, status_code=status.HTTP_201_CREATED, summary="Crear promoción")
def create_promotion(payload: PromotionCreate, db: DbSession, actor=Depends(require_roles("ADMINISTRADOR"))):
    return PromotionService(db).create(payload, actor.id_usuario)


@router.get("", response_model=list[SaleRead], summary="Listar ventas")
def list_sales(db: DbSession, actor=Depends(require_permissions("sales:read")), offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return SalesService(db).list(offset, limit, actor.id_usuario)


@router.get("/{sale_id}/ticket", summary="Consultar ticket de venta")
def get_ticket(sale_id: int, db: DbSession, actor=Depends(require_permissions("sales:read")), copy: bool = False):
    return SalesService(db).ticket(sale_id, copy, actor.id_usuario)


@router.post("/{sale_id}/ticket/print", summary="Enviar ticket al agente local ESC/POS")
def print_ticket(sale_id: int, db: DbSession, actor=Depends(require_permissions("sales:write")), copy: bool = False, open_drawer: bool = False):
    ticket = SalesService(db).ticket(sale_id, copy, actor.id_usuario)
    return LocalEscPosPrintAgent().send_ticket(ticket, open_drawer=open_drawer)


@router.get("/{sale_id}", response_model=SaleRead, summary="Consultar venta")
def get_sale(sale_id: int, db: DbSession, actor=Depends(require_permissions("sales:read"))):
    return SalesService(db).get(sale_id, actor.id_usuario)


@router.post("", response_model=SaleRead, status_code=status.HTTP_201_CREATED, summary="Crear borrador de venta POS")
def create_sale(payload: SaleCreate, db: DbSession, actor=Depends(require_permissions("sales:write"))):
    return SalesService(db).create(payload, actor.id_usuario)


@router.post("/{sale_id}/suspend", response_model=SaleRead, summary="Suspender venta en espera")
def suspend_sale(sale_id: int, payload: SaleSuspend, db: DbSession, actor=Depends(require_permissions("sales:write"))):
    return SalesService(db).suspend(sale_id, payload, actor.id_usuario)


@router.post("/{sale_id}/resume", response_model=SaleRead, summary="Recuperar venta en espera")
def resume_sale(sale_id: int, db: DbSession, actor=Depends(require_permissions("sales:write"))):
    return SalesService(db).resume(sale_id, actor.id_usuario)


@router.post("/{sale_id}/cancel", response_model=SaleRead, summary="Cancelar borrador o venta en espera antes del cierre")
def cancel_sale(sale_id: int, db: DbSession, actor=Depends(require_permissions("sales:write"))):
    return SalesService(db).cancel_pending(sale_id, actor.id_usuario)


@router.post("/{sale_id}/confirm", response_model=SaleRead, summary="Confirmar cobro y descontar inventario")
def confirm_sale(sale_id: int, payload: SaleConfirm, db: DbSession, actor=Depends(require_permissions("sales:write"))):
    return SalesService(db).confirm(sale_id, payload, actor.id_usuario)


@router.post("/{sale_id}/void", response_model=SaleRead, summary="Anular comprobante con autorización administrativa")
def void_sale(sale_id: int, payload: SaleVoid, db: DbSession, actor=Depends(require_roles("ADMINISTRADOR"))):
    return SalesService(db).void(sale_id, payload, actor.id_usuario)
