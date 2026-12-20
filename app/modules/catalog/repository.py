from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Category, Product


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, category_id: int) -> Category | None:
        return self.db.get(Category, category_id)

    def get_by_name(self, name: str) -> Category | None:
        return self.db.scalar(select(Category).where(Category.name == name))

    def list(self, offset: int = 0, limit: int = 100) -> list[Category]:
        return list(self.db.scalars(select(Category).order_by(Category.name).offset(offset).limit(limit)))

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
        return self.db.scalar(select(Product).where(Product.barcode == barcode))

    def list(self, offset: int = 0, limit: int = 100) -> list[Product]:
        return list(self.db.scalars(select(Product).order_by(Product.name).offset(offset).limit(limit)))

    def add(self, product: Product) -> Product:
        self.db.add(product)
        self.db.flush()
        return product
