from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.quantities import validate_quantity_for_unit
from app.modules.catalog.models import Category, Product
from app.modules.catalog.repository import CategoryRepository, ProductRepository
from app.modules.catalog.schemas import CategoryCreate, CategoryUpdate, ProductCreate, ProductUpdate
from app.modules.configuration.models import GeneralParameter


class CatalogService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.categories = CategoryRepository(db)
        self.products = ProductRepository(db)

    def _validate_vat(self, vat_rate) -> None:
        parameters = self.db.get(GeneralParameter, 1)
        current_rate = parameters.tasa_iva if parameters else 15
        if vat_rate not in (0, current_rate):
            raise BusinessRuleError(f"La tarifa IVA debe ser 0% o la tarifa vigente ({current_rate}%).")

    def list_categories(self, offset: int = 0, limit: int = 100) -> list[Category]:
        return self.categories.list(offset, limit)

    def create_category(self, data: CategoryCreate, actor_id: int) -> Category:
        name = data.nombre.strip()
        if self.categories.get_by_name(name):
            raise BusinessRuleError("Ya existe una categoría con ese nombre.")
        category = Category(nombre=name, descripcion=data.descripcion)
        try:
            result = self.categories.add(category)
            record_audit(db=self.db, user_id=actor_id, entity="CATEGORIA", action="CREAR", new_value={"nombre": name})
            self.db.commit()
            self.db.refresh(result)
            return result
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("No se pudo registrar la categoría por conflicto de datos.") from exc

    def update_category(self, category_id: int, data: CategoryUpdate, actor_id: int) -> Category:
        category = self.categories.get(category_id)
        if category is None:
            raise ResourceNotFoundError("Categoría no encontrada.")
        old = {"nombre": category.nombre, "descripcion": category.descripcion, "activo": category.activo}
        values = data.model_dump(exclude_unset=True)
        if values.get("nombre"):
            name = values["nombre"].strip()
            duplicate = self.categories.get_by_name(name)
            if duplicate and duplicate.id_categoria != category_id:
                raise BusinessRuleError("Ya existe una categoría con ese nombre.")
            values["nombre"] = name
        if values.get("activo") is False and self.products.has_active_products(category_id):
            raise BusinessRuleError("No se puede inactivar una categoría que tiene productos activos.")
        for key, value in values.items():
            setattr(category, key, value)
        record_audit(db=self.db, user_id=actor_id, entity="CATEGORIA", action="ACTUALIZAR", old_value=old, new_value=values)
        self.db.commit()
        self.db.refresh(category)
        return category

    def lookup_products(self, barcode: str | None = None, name: str | None = None, limit: int = 20) -> list[Product]:
        if not barcode and not name:
            raise BusinessRuleError("Ingrese un código de barras o parte del nombre del producto.")
        return self.products.search(barcode, name, limit)

    def list_products(self, offset: int = 0, limit: int = 100, active_only: bool = True) -> list[Product]:
        return self.products.list(offset, limit, active_only)

    def create_product(self, data: ProductCreate, actor_id: int) -> Product:
        barcode = data.codigo_barras.strip()
        if self.products.get_by_barcode(barcode):
            raise BusinessRuleError("El código de barras ya está registrado.")
        category = self.categories.get(data.id_categoria)
        if category is None or not category.activo:
            raise BusinessRuleError("La categoría indicada no existe o está inactiva.")
        self._validate_vat(data.tarifa_iva)
        validate_quantity_for_unit(data.stock_minimo, data.unidad_medida, "stock mínimo")
        product = Product(**data.model_dump(exclude={"codigo_barras", "nombre"}), codigo_barras=barcode, nombre=data.nombre.strip())
        try:
            result = self.products.add(product)
            record_audit(db=self.db, user_id=actor_id, entity="PRODUCTO", action="CREAR", new_value={"id_producto": result.id_producto, "codigo_barras": barcode, "nombre": result.nombre})
            self.db.commit()
            self.db.refresh(result)
            return result
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("No se pudo registrar el producto por conflicto de datos.") from exc

    def update_product(self, product_id: int, data: ProductUpdate, actor_id: int) -> Product:
        product = self.products.get(product_id)
        if product is None:
            raise ResourceNotFoundError("Producto no encontrado.")
        old = {"codigo_barras": product.codigo_barras, "nombre": product.nombre, "precio_venta": str(product.precio_venta), "activo": product.activo}
        values = data.model_dump(exclude_unset=True)
        if values.get("codigo_barras"):
            barcode = values["codigo_barras"].strip()
            duplicate = self.products.get_by_barcode(barcode)
            if duplicate and duplicate.id_producto != product_id:
                raise BusinessRuleError("El código de barras ya está registrado.")
            values["codigo_barras"] = barcode
        if "id_categoria" in values:
            category = self.categories.get(values["id_categoria"])
            if category is None or not category.activo:
                raise BusinessRuleError("La categoría indicada no existe o está inactiva.")
        if "tarifa_iva" in values and values["tarifa_iva"] is not None:
            self._validate_vat(values["tarifa_iva"])
        unit = values.get("unidad_medida") or product.unidad_medida
        minimum_stock = values.get("stock_minimo")
        if minimum_stock is None:
            minimum_stock = product.stock_minimo
        validate_quantity_for_unit(minimum_stock, unit, "stock mínimo")
        validate_quantity_for_unit(product.stock_actual, unit, "stock actual")
        if values.get("nombre"):
            values["nombre"] = values["nombre"].strip()
        for key, value in values.items():
            if value is not None:
                setattr(product, key, value)
        new = {"codigo_barras": product.codigo_barras, "nombre": product.nombre, "precio_venta": str(product.precio_venta), "activo": product.activo}
        record_audit(db=self.db, user_id=actor_id, entity="PRODUCTO", action="ACTUALIZAR", old_value=old, new_value=new)
        self.db.commit()
        self.db.refresh(product)
        return product
