from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.validators import validate_ecuadorian_cedula, validate_ecuadorian_ruc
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
            correo=str(data.correo) if data.correo else None,
            consumidor_final=False,
        )
        self.db.add(customer)
        self.db.flush()
        record_audit(db=self.db, user_id=actor_id, entity="CLIENTE", action="CREAR", new_value={"id_cliente": customer.id_cliente, "identificacion": customer.identificacion})
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def update(self, customer_id: int, data: CustomerUpdate, actor_id: int) -> Customer:
        customer = self.repo.get(customer_id)
        if customer is None:
            raise ResourceNotFoundError("Cliente no encontrado.")
        if customer.consumidor_final:
            raise BusinessRuleError("El registro Consumidor Final no se puede modificar.")
        old = {"nombres_razon_social": customer.nombres_razon_social, "telefono": customer.telefono, "correo": customer.correo}
        for key, value in data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(customer, key, value)
        record_audit(db=self.db, user_id=actor_id, entity="CLIENTE", action="ACTUALIZAR", old_value=old, new_value={"nombres_razon_social": customer.nombres_razon_social, "telefono": customer.telefono, "correo": customer.correo})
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
        from app.modules.catalog.models import Product
        popular_products = []
        for product_id, amount in popular:
            product = self.db.get(Product, product_id)
            if product:
                popular_products.append({"id_producto": product_id, "nombre": product.nombre, "cantidad": amount})
        return {
            "id_cliente": customer.id_cliente,
            "nombre_cliente": customer.nombres_razon_social,
            "numero_compras": len(sales),
            "gasto_acumulado": spent,
            "productos_frecuentes": popular_products,
            "ventas": [{"id_venta": s.id_venta, "ticket": s.num_secuencial, "fecha_hora": s.fecha_hora, "total": s.total_pagar} for s in sales],
        }
