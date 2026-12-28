from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions
from app.db.session import get_db
from app.modules.customers.schemas import CustomerCreate, CustomerHistoryRead, CustomerRead, CustomerUpdate
from app.modules.customers.service import CustomerService

router = APIRouter(prefix="/customers", tags=["Clientes"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[CustomerRead], summary="Buscar y listar clientes")
def list_customers(db: DbSession, _: Annotated[object, Depends(require_permissions("customers:read"))], search: str | None = None, offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return CustomerService(db).list(search, offset, limit)


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED, summary="Registrar cliente")
def create_customer(payload: CustomerCreate, db: DbSession, actor=Depends(require_permissions("customers:write"))):
    return CustomerService(db).create(payload, actor.id_usuario)


@router.patch("/{customer_id}", response_model=CustomerRead, summary="Actualizar datos del cliente")
def update_customer(customer_id: int, payload: CustomerUpdate, db: DbSession, actor=Depends(require_permissions("customers:write"))):
    return CustomerService(db).update(customer_id, payload, actor.id_usuario)


@router.get("/{customer_id}/history", response_model=CustomerHistoryRead, summary="Consultar historial y preferencias")
def customer_history(customer_id: int, db: DbSession, _: Annotated[object, Depends(require_permissions("customers:read"))]):
    return CustomerService(db).history(customer_id)
