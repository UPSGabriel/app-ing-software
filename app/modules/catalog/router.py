from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.catalog.schemas import CategoryCreate, CategoryRead, ProductCreate, ProductRead
from app.modules.catalog.service import CatalogService

router = APIRouter(prefix="/catalog", tags=["Catálogo"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/categories", response_model=list[CategoryRead], summary="Listar categorías")
def list_categories(db: DbSession, offset: int = 0, limit: int = Query(default=100, ge=1, le=200)):
    return CatalogService(db).list_categories(offset, limit)


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED, summary="Crear categoría")
def create_category(payload: CategoryCreate, db: DbSession):
    return CatalogService(db).create_category(payload)


@router.get("/products", response_model=list[ProductRead], summary="Listar productos")
def list_products(db: DbSession, offset: int = 0, limit: int = Query(default=100, ge=1, le=200)):
    return CatalogService(db).list_products(offset, limit)


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED, summary="Crear producto")
def create_product(payload: ProductCreate, db: DbSession):
    return CatalogService(db).create_product(payload)
