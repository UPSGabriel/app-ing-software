from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.configuration.models import AuditLog, GeneralParameter, Role, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def by_username(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username))

    def by_cedula(self, cedula: str) -> User | None:
        return self.db.scalar(select(User).where(User.cedula == cedula))

    def list(self, offset: int = 0, limit: int = 100) -> list[User]:
        statement = select(User).order_by(User.nombres).offset(offset).limit(limit)
        return list(self.db.scalars(statement))


class RoleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, role_id: int) -> Role | None:
        return self.db.get(Role, role_id)

    def by_name(self, name: str) -> Role | None:
        return self.db.scalar(select(Role).where(Role.nombre == name))

    def list(self) -> list[Role]:
        return list(self.db.scalars(select(Role).order_by(Role.nombre)))


class ParameterRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_singleton(self) -> GeneralParameter | None:
        return self.db.scalar(select(GeneralParameter).order_by(GeneralParameter.id_parametro).limit(1))

class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_history(
        self,
        entity: str | None = None,
        action: str | None = None,
        user_id: int | None = None,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[tuple[AuditLog, str, str]]:
        statement = (
            select(AuditLog, User.username, User.nombres)
            .join(User, User.id_usuario == AuditLog.id_usuario)
        )
        if entity:
            statement = statement.where(AuditLog.entidad.ilike(f"%{entity.strip()}%"))
        if action:
            statement = statement.where(AuditLog.accion.ilike(f"%{action.strip()}%"))
        if user_id is not None:
            statement = statement.where(AuditLog.id_usuario == user_id)
        if start_at:
            statement = statement.where(AuditLog.fecha_hora >= start_at)
        if end_at:
            statement = statement.where(AuditLog.fecha_hora <= end_at)
        return list(
            self.db.execute(
                statement
                .order_by(AuditLog.fecha_hora.desc(), AuditLog.id_auditoria.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
