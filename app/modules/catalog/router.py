from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions
from app.db.session import get_db
from app.modules.catalog.schemas import CategoryCreate, CategoryRead, CategoryUpdate, ProductCreate, ProductRead, ProductUpdate
from app.modules.catalog.service import CatalogService

router = APIRouter(prefix="/catalog", tags=["Catálogo"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/categories", response_model=list[CategoryRead], summary="Listar categorías")
def list_categories(db: DbSession, _: Annotated[object, Depends(require_permissions("catalog:read"))], offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200)):
    return CatalogService(db).list_categories(offset, limit)


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED, summary="Crear categoría")
def create_category(payload: CategoryCreate, db: DbSession, actor=Depends(require_permissions("catalog:write"))):
    return CatalogService(db).create_category(payload, actor.id_usuario)


@router.patch("/categories/{category_id}", response_model=CategoryRead, summary="Modificar o inactivar categoría")
def update_category(category_id: int, payload: CategoryUpdate, db: DbSession, actor=Depends(require_permissions("catalog:write"))):
    return CatalogService(db).update_category(category_id, payload, actor.id_usuario)


@router.get("/products/lookup", response_model=list[ProductRead], summary="Buscar producto por código de barras o nombre")
def lookup_products(db: DbSession, _: Annotated[object, Depends(require_permissions("catalog:read"))], barcode: str | None = None, q: str | None = None, limit: int = Query(default=20, ge=1, le=100)):
    return CatalogService(db).lookup_products(barcode, q, limit)


@router.get("/products", response_model=list[ProductRead], summary="Listar productos")
def list_products(db: DbSession, _: Annotated[object, Depends(require_permissions("catalog:read"))], offset: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=200), include_inactive: bool = False):
    return CatalogService(db).list_products(offset, limit, active_only=not include_inactive)


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED, summary="Crear producto")
def create_product(payload: ProductCreate, db: DbSession, actor=Depends(require_permissions("catalog:write"))):
    return CatalogService(db).create_product(payload, actor.id_usuario)


@router.patch("/products/{product_id}", response_model=ProductRead, summary="Modificar o inactivar producto")
def update_product(product_id: int, payload: ProductUpdate, db: DbSession, actor=Depends(require_permissions("catalog:write"))):
    return CatalogService(db).update_product(product_id, payload, actor.id_usuario)
