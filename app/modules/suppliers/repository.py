from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.suppliers.models import Purchase, PurchaseDetail, Supplier


class SupplierRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, supplier_id: int) -> Supplier | None:
        return self.db.get(Supplier, supplier_id)

    def by_ruc(self, ruc: str) -> Supplier | None:
        return self.db.scalar(select(Supplier).where(Supplier.ruc == ruc))

    def list(self, offset: int = 0, limit: int = 100) -> list[Supplier]:
        statement = select(Supplier).order_by(Supplier.razon_social).offset(offset).limit(limit)
        return list(self.db.scalars(statement))


class PurchaseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, purchase_id: int, lock: bool = False) -> Purchase | None:
        statement = select(Purchase).where(Purchase.id_compra == purchase_id)
        if lock:
            statement = statement.with_for_update()
        return self.db.scalar(statement)

    def details(self, purchase_id: int, lock: bool = False) -> list[PurchaseDetail]:
        statement = select(PurchaseDetail).where(PurchaseDetail.id_compra == purchase_id).order_by(PurchaseDetail.id_det_compra)
        if lock:
            statement = statement.with_for_update()
        return list(self.db.scalars(statement))

    def list(
        self,
        supplier_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        product_id: int | None = None,
        status: str | None = None,
        document: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[Purchase]:
        statement = select(Purchase).order_by(Purchase.fecha_compra.desc(), Purchase.id_compra.desc())
        if supplier_id:
            statement = statement.where(Purchase.id_proveedor == supplier_id)
        if start_date:
            statement = statement.where(Purchase.fecha_compra >= start_date)
        if end_date:
            statement = statement.where(Purchase.fecha_compra <= end_date)
        if product_id:
            matching_purchases = select(PurchaseDetail.id_compra).where(PurchaseDetail.id_producto == product_id)
            statement = statement.where(Purchase.id_compra.in_(matching_purchases))
        if status:
            statement = statement.where(Purchase.estado == status)
        if document:
            statement = statement.where(Purchase.numero_factura.ilike(f"%{document.strip()}%"))
        return list(self.db.scalars(statement.offset(offset).limit(limit)))
