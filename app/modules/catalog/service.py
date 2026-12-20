from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.modules.catalog.models import Category, Product
from app.modules.catalog.repository import CategoryRepository, ProductRepository
from app.modules.catalog.schemas import CategoryCreate, ProductCreate


class CatalogService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.categories = CategoryRepository(db)
        self.products = ProductRepository(db)

    def list_categories(self, offset: int = 0, limit: int = 100) -> list[Category]:
        return self.categories.list(offset, limit)

    def create_category(self, data: CategoryCreate) -> Category:
        if self.categories.get_by_name(data.name.strip()):
            raise BusinessRuleError("Ya existe una categoría con ese nombre.")
        category = Category(name=data.name.strip(), description=data.description)
        try:
            result = self.categories.add(category)
            self.db.commit()
            self.db.refresh(result)
            return result
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("No se pudo registrar la categoría por conflicto de datos.") from exc

    def list_products(self, offset: int = 0, limit: int = 100) -> list[Product]:
        return self.products.list(offset, limit)

    def create_product(self, data: ProductCreate) -> Product:
        if self.products.get_by_barcode(data.barcode.strip()):
            raise BusinessRuleError("El código de barras ya está registrado.")
        category = self.categories.get(data.category_id)
        if category is None or not category.is_active:
            raise BusinessRuleError("La categoría indicada no existe o está inactiva.")
        product = Product(**data.model_dump(exclude={"barcode", "name"}), barcode=data.barcode.strip(), name=data.name.strip())
        try:
            result = self.products.add(product)
            self.db.commit()
            self.db.refresh(result)
            return result
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("No se pudo registrar el producto por conflicto de datos.") from exc
