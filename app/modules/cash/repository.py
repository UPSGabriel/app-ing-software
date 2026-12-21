from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.cash.models import CashShift


class CashRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, shift_id: int, lock: bool = False) -> CashShift | None:
        statement = select(CashShift).where(CashShift.id_turno == shift_id)
        if lock:
            statement = statement.with_for_update()
        return self.db.scalar(statement)

    def open_for_register(self, register_number: int, lock: bool = False) -> CashShift | None:
        statement = select(CashShift).where(
            CashShift.numero_caja == register_number,
            CashShift.estado == "ABIERTO",
        )
        if lock:
            statement = statement.with_for_update()
        return self.db.scalar(statement)

    def open_for_user(self, user_id: int) -> CashShift | None:
        statement = select(CashShift).where(
            CashShift.id_usuario == user_id,
            CashShift.estado == "ABIERTO",
        )
        return self.db.scalar(statement)

    def list(self, offset: int = 0, limit: int = 100) -> list[CashShift]:
        statement = select(CashShift).order_by(CashShift.fecha_apertura.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(statement))
