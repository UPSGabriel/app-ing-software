from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.modules.health.router import router as health_router
from app.modules.catalog.router import router as catalog_router
from app.modules.configuration.router import router as configuration_router
from app.modules.suppliers.router import router as suppliers_router
from app.modules.inventory.router import router as inventory_router
from app.modules.cash.router import router as cash_router
from app.modules.sales.router import router as sales_router
from app.modules.customers.router import router as customers_router
from app.modules.reports.router import router as reports_router

app = FastAPI(
    title=settings.app_name,
    version="0.7.0",
    description="API REST del Sistema de Gestión de Minimercado (SGM v1.0), para operación local en red LAN.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(configuration_router, prefix=settings.api_v1_prefix)
app.include_router(catalog_router, prefix=settings.api_v1_prefix)
app.include_router(suppliers_router, prefix=settings.api_v1_prefix)
app.include_router(inventory_router, prefix=settings.api_v1_prefix)
app.include_router(cash_router, prefix=settings.api_v1_prefix)
app.include_router(sales_router, prefix=settings.api_v1_prefix)
app.include_router(customers_router, prefix=settings.api_v1_prefix)
app.include_router(reports_router, prefix=settings.api_v1_prefix)


@app.exception_handler(BusinessRuleError)
async def business_rule_exception_handler(request: Request, exc: BusinessRuleError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(ResourceNotFoundError)
async def resource_not_found_handler(request: Request, exc: ResourceNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/", tags=["Sistema"], summary="Información de la API")
def root() -> dict[str, str]:
    return {"name": settings.app_name, "version": "0.7.0", "docs": "/docs"}
