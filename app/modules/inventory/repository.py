from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Product
from app.modules.inventory.models import InventoryLot, InventoryMovement


class InventoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def movements(self, product_id: int | None = None, offset: int = 0, limit: int = 100) -> list[InventoryMovement]:
        statement = select(InventoryMovement).order_by(InventoryMovement.fecha_hora.desc()).offset(offset).limit(limit)
        if product_id:
            statement = statement.where(InventoryMovement.id_producto == product_id)
        return list(self.db.scalars(statement))

    def low_stock(self) -> list[Product]:
        statement = select(Product).where(Product.activo.is_(True), Product.stock_actual <= Product.stock_minimo)
        return list(self.db.scalars(statement))

    def expiring_lots(self, days: int) -> list[tuple[InventoryLot, Product]]:
        cutoff = date.today() + timedelta(days=days)
        statement = (
            select(InventoryLot, Product)
            .join(Product, Product.id_producto == InventoryLot.id_producto)
            .where(InventoryLot.cant_actual > 0, InventoryLot.fecha_caducidad.is_not(None), InventoryLot.fecha_caducidad <= cutoff)
            .order_by(InventoryLot.fecha_caducidad)
        )
        return list(self.db.execute(statement).all())
