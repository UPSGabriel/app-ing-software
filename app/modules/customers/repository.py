from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.customers.models import Customer


class CustomerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, customer_id: int) -> Customer | None:
        return self.db.get(Customer, customer_id)

    def by_identification(self, identification: str) -> Customer | None:
        return self.db.scalar(select(Customer).where(Customer.identificacion == identification))

    def list(self, search: str | None = None, offset: int = 0, limit: int = 100) -> list[Customer]:
        statement = select(Customer).order_by(Customer.nombres_razon_social)
        if search:
            term = f"%{search.strip()}%"
            statement = statement.where(
                Customer.identificacion.ilike(term) | Customer.nombres_razon_social.ilike(term)
            )
        return list(self.db.scalars(statement.offset(offset).limit(limit)))
