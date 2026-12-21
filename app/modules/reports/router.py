from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_permissions
from app.db.session import get_db
from app.modules.reports.exporter import export_rows
from app.modules.reports.service import ReportService

router = APIRouter(prefix="/reports", tags=["Reportes"])
DbSession = Annotated[Session, Depends(get_db)]


def _export_or_json(title: str, rows, file_format: str, filename: str):
    if file_format == "json":
        return rows
    if isinstance(rows, dict):
        flattened = []
        for section, values in rows.items():
            if isinstance(values, list):
                flattened.extend({"seccion": section, **value} for value in values)
            elif isinstance(values, dict):
                flattened.append({"seccion": section, **values})
        rows = flattened
    return export_rows(title, rows, file_format, filename)


@router.get("/inventory", summary="Reporte de inventario valorizado")
def inventory_report(
    db: DbSession,
    _: Annotated[object, Depends(require_permissions("reports:read"))],
    category_id: int | None = None,
    supplier_id: int | None = None,
    status: str = Query(default="TODOS", pattern=r"^(TODOS|STOCK_BAJO|SIN_STOCK|POR_CADUCAR)$"),
    format: str = Query(default="json", pattern=r"^(json|csv|xlsx|pdf)$"),
):
    rows = ReportService(db).inventory(category_id, supplier_id, status)
    return _export_or_json("Reporte de inventario SGM", rows, format, "reporte-inventario")


@router.get("/sales", summary="Reporte de ventas por producto y categoría")
def sales_report(
    start_date: date,
    end_date: date,
    db: DbSession,
    _: Annotated[object, Depends(require_permissions("reports:read"))],
    category_id: int | None = None,
    product_id: int | None = None,
    user_id: int | None = None,
    order_by: str = Query(default="UNIDADES", pattern=r"^(UNIDADES|INGRESOS)$"),
    format: str = Query(default="json", pattern=r"^(json|csv|xlsx|pdf)$"),
):
    rows = ReportService(db).sales(start_date, end_date, category_id, product_id, user_id, order_by)
    return _export_or_json("Reporte de ventas SGM", rows, format, "reporte-ventas")


@router.get("/cash-shifts/{shift_id}", summary="Informe de cierre y auditoría de caja")
def cash_shift_report(
    shift_id: int,
    db: DbSession,
    _: Annotated[object, Depends(require_permissions("reports:read"))],
    format: str = Query(default="json", pattern=r"^(json|csv|xlsx|pdf)$"),
):
    report = ReportService(db).cash_shift(shift_id)
    return _export_or_json("Informe de turno de caja SGM", report, format, f"cierre-caja-{shift_id}")


@router.get("/frequent-customers", summary="Ranking de clientes frecuentes")
def frequent_customers_report(
    start_date: date,
    end_date: date,
    db: DbSession,
    _: Annotated[object, Depends(require_permissions("reports:read"))],
    limit: int = Query(default=20, ge=1, le=100),
    category_id: int | None = None,
    order_by: str = Query(default="COMPRAS", pattern=r"^(COMPRAS|MONTO)$"),
    format: str = Query(default="json", pattern=r"^(json|csv|xlsx|pdf)$"),
):
    rows = ReportService(db).frequent_customers(start_date, end_date, limit, category_id, order_by)
    return _export_or_json("Reporte de clientes frecuentes SGM", rows, format, "clientes-frecuentes")
