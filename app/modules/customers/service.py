from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.validators import validate_ecuadorian_cedula, validate_ecuadorian_ruc
from app.modules.catalog.models import Category, Product
from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository
from app.modules.customers.schemas import CustomerCreate, CustomerUpdate
from app.modules.sales.models import Sale, SaleDetail


class CustomerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CustomerRepository(db)

    def _validate_document(self, kind: str, identification: str) -> None:
        if kind == "CEDULA" and not validate_ecuadorian_cedula(identification):
            raise BusinessRuleError("La cédula ecuatoriana no es válida.")
        if kind == "RUC" and not validate_ecuadorian_ruc(identification):
            raise BusinessRuleError("El RUC ecuatoriano no es válido.")
        if kind == "PASAPORTE" and not identification.replace("-", "").isalnum():
            raise BusinessRuleError("El pasaporte contiene caracteres no permitidos.")

    def list(self, search: str | None = None, offset: int = 0, limit: int = 100) -> list[Customer]:
        return self.repo.list(search, offset, limit)

    def create(self, data: CustomerCreate, actor_id: int) -> Customer:
        self._validate_document(data.tipo_doc, data.identificacion)
        if self.repo.by_identification(data.identificacion):
            raise BusinessRuleError("La identificación ya está registrada.")
        customer = Customer(
            tipo_doc=data.tipo_doc,
            identificacion=data.identificacion,
            nombres_razon_social=data.nombres_razon_social.strip(),
            telefono=data.telefono,
            direccion=data.direccion,
            correo=str(data.correo) if data.correo else None,
            consumidor_final=False,
        )
        try:
            self.db.add(customer)
            self.db.flush()
            record_audit(db=self.db, user_id=actor_id, entity="CLIENTE", action="CREAR", new_value={"id_cliente": customer.id_cliente, "identificacion": customer.identificacion})
            self.db.commit()
            self.db.refresh(customer)
            return customer
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("La identificación ya fue registrada por otra operación.") from exc

    def update(self, customer_id: int, data: CustomerUpdate, actor_id: int) -> Customer:
        customer = self.repo.get(customer_id)
        if customer is None:
            raise ResourceNotFoundError("Cliente no encontrado.")
        if customer.consumidor_final:
            raise BusinessRuleError("El registro Consumidor Final no se puede modificar.")
        old = {"nombres_razon_social": customer.nombres_razon_social, "telefono": customer.telefono, "direccion": customer.direccion, "correo": customer.correo}
        for key, value in data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(customer, key, value)
        record_audit(db=self.db, user_id=actor_id, entity="CLIENTE", action="ACTUALIZAR", old_value=old, new_value={"nombres_razon_social": customer.nombres_razon_social, "telefono": customer.telefono, "direccion": customer.direccion, "correo": customer.correo})
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def history(self, customer_id: int) -> dict:
        customer = self.repo.get(customer_id)
        if customer is None:
            raise ResourceNotFoundError("Cliente no encontrado.")
        sales = list(self.db.scalars(
            select(Sale)
            .where(Sale.id_cliente == customer_id, Sale.estado == "CONFIRMADA")
            .order_by(Sale.fecha_hora.desc())
        ))
        spent = self.db.scalar(
            select(func.coalesce(func.sum(Sale.total_pagar), 0))
            .where(Sale.id_cliente == customer_id, Sale.estado == "CONFIRMADA")
        ) or Decimal("0.00")
        popular = self.db.execute(
            select(SaleDetail.id_producto, func.sum(SaleDetail.cantidad).label("cantidad"))
            .join(Sale, Sale.id_venta == SaleDetail.id_venta)
            .where(Sale.id_cliente == customer_id, Sale.estado == "CONFIRMADA")
            .group_by(SaleDetail.id_producto)
            .order_by(func.sum(SaleDetail.cantidad).desc())
            .limit(10)
        ).all()
        popular_products = []
        for product_id, amount in popular:
            product = self.db.get(Product, product_id)
            if product:
                popular_products.append({"id_producto": product_id, "nombre": product.nombre, "cantidad": amount})
        preferred_category = self.db.scalar(
            select(Category.nombre)
            .select_from(SaleDetail)
            .join(Product, Product.id_producto == SaleDetail.id_producto)
            .join(Sale, Sale.id_venta == SaleDetail.id_venta)
            .join(Category, Category.id_categoria == Product.id_categoria)
            .where(Sale.id_cliente == customer_id, Sale.estado == "CONFIRMADA")
            .group_by(Category.id_categoria, Category.nombre)
            .order_by(func.sum(SaleDetail.cantidad).desc())
            .limit(1)
        )
        return {
            "id_cliente": customer.id_cliente,
            "nombre_cliente": customer.nombres_razon_social,
            "numero_compras": len(sales),
            "gasto_acumulado": spent,
            "categoria_preferida": preferred_category,
            "productos_frecuentes": popular_products,
            "ventas": [{"id_venta": s.id_venta, "ticket": s.num_secuencial, "fecha_hora": s.fecha_hora, "total": s.total_pagar} for s in sales],
        }
