from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.configuration.models import GeneralParameter, Role, User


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
