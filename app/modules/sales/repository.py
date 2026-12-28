from datetime import date
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.sales.models import Payment, Promotion, PromotionProduct, Sale, SaleDetail


class SalesRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, sale_id: int, lock: bool = False) -> Sale | None:
        statement = select(Sale).where(Sale.id_venta == sale_id)
        if lock:
            statement = statement.with_for_update()
        return self.db.scalar(statement)

    def details(self, sale_id: int, lock: bool = False) -> list[SaleDetail]:
        statement = select(SaleDetail).where(SaleDetail.id_venta == sale_id).order_by(SaleDetail.id_det_venta)
        if lock:
            statement = statement.with_for_update()
        return list(self.db.scalars(statement))

    def payments(self, sale_id: int) -> list[Payment]:
        return list(self.db.scalars(select(Payment).where(Payment.id_venta == sale_id).order_by(Payment.id_pago)))

    def list(self, offset: int = 0, limit: int = 100, user_id: int | None = None) -> list[Sale]:
        statement = select(Sale)
        if user_id is not None:
            statement = statement.where(Sale.id_usuario == user_id)
        statement = statement.order_by(Sale.fecha_hora.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(statement))

    def active_promotions(self, on_date: date) -> List[Promotion]:
        statement = select(Promotion).where(
            Promotion.activa.is_(True),
            Promotion.fecha_inicio <= on_date,
            Promotion.fecha_fin >= on_date,
        )
        return list(self.db.scalars(statement))

    def promotion_products(self, promotion_id: int) -> List[PromotionProduct]:
        return list(self.db.scalars(select(PromotionProduct).where(PromotionProduct.id_promocion == promotion_id)))
