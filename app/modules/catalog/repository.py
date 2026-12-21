from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Category, Product


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, category_id: int) -> Category | None:
        return self.db.get(Category, category_id)

    def get_by_name(self, name: str) -> Category | None:
        return self.db.scalar(select(Category).where(Category.nombre == name))

    def list(self, offset: int = 0, limit: int = 100) -> list[Category]:
        statement = select(Category).order_by(Category.nombre).offset(offset).limit(limit)
        return list(self.db.scalars(statement))

    def add(self, category: Category) -> Category:
        self.db.add(category)
        self.db.flush()
        return category


class ProductRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, product_id: int) -> Product | None:
        return self.db.get(Product, product_id)

    def get_by_barcode(self, barcode: str) -> Product | None:
        return self.db.scalar(select(Product).where(Product.codigo_barras == barcode))

    def search(self, barcode: str | None = None, name: str | None = None, limit: int = 20) -> list[Product]:
        statement = select(Product).where(Product.activo.is_(True))
        filters = []
        if barcode:
            filters.append(Product.codigo_barras == barcode.strip())
        if name:
            filters.append(Product.nombre.ilike(f"%{name.strip()}%"))
        if filters:
            statement = statement.where(or_(*filters))
        else:
            return []
        return list(self.db.scalars(statement.order_by(Product.nombre).limit(limit)))

    def list(self, offset: int = 0, limit: int = 100, active_only: bool = True) -> list[Product]:
        statement = select(Product)
        if active_only:
            statement = statement.where(Product.activo.is_(True))
        statement = statement.order_by(Product.nombre).offset(offset).limit(limit)
        return list(self.db.scalars(statement))

    def add(self, product: Product) -> Product:
        self.db.add(product)
        self.db.flush()
        return product

    def has_active_products(self, category_id: int) -> bool:
        statement = select(Product.id_producto).where(
            Product.id_categoria == category_id,
            Product.activo.is_(True),
        ).limit(1)
        return self.db.scalar(statement) is not None
