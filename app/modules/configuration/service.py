from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.security import hash_password
from app.core.validators import validate_ecuadorian_cedula, validate_ecuadorian_ruc
from app.modules.configuration.models import GeneralParameter, User
from app.modules.configuration.repository import ParameterRepository, RoleRepository, UserRepository
from app.modules.configuration.schemas import GeneralParameterUpdate, UserCreate, UserUpdate


class ConfigurationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)
        self.parameters = ParameterRepository(db)

    def list_users(self, offset: int = 0, limit: int = 100) -> list[User]:
        return self.users.list(offset, limit)

    def create_user(self, data: UserCreate, actor_id: int) -> User:
        if not validate_ecuadorian_cedula(data.cedula):
            raise BusinessRuleError("La cédula ecuatoriana no es válida.")
        if self.users.by_username(data.username.strip().lower()):
            raise BusinessRuleError("El nombre de usuario ya está registrado.")
        if self.users.by_cedula(data.cedula):
            raise BusinessRuleError("La cédula ya está registrada.")
        role = self.roles.get(data.id_rol)
        if role is None or not role.activo:
            raise BusinessRuleError("El rol seleccionado no existe o está inactivo.")
        user = User(
            id_rol=data.id_rol,
            cedula=data.cedula,
            nombres=data.nombres.strip(),
            username=data.username.strip().lower(),
            password_hash=hash_password(data.password),
        )
        try:
            self.db.add(user)
            self.db.flush()
            record_audit(db=self.db, user_id=actor_id, entity="USUARIO", action="CREAR", new_value={"id_usuario": user.id_usuario, "username": user.username, "id_rol": user.id_rol})
            self.db.commit()
            self.db.refresh(user)
            return user
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("No se pudo registrar el usuario por un conflicto de datos.") from exc

    def update_user(self, user_id: int, data: UserUpdate, actor_id: int) -> User:
        user = self.users.get(user_id)
        if user is None:
            raise ResourceNotFoundError("Usuario no encontrado.")
        old = {"nombres": user.nombres, "id_rol": user.id_rol, "activo": user.activo}
        values = data.model_dump(exclude_unset=True)
        if values.get("id_rol") is not None:
            role = self.roles.get(values["id_rol"])
            if role is None or not role.activo:
                raise BusinessRuleError("El rol seleccionado no existe o está inactivo.")
        new_password = values.pop("password", None)
        if new_password:
            user.password_hash = hash_password(new_password)
            user.intentos_fallidos = 0
            user.bloqueado_hasta = None
        for key, value in values.items():
            if value is not None:
                setattr(user, key, value)
        record_audit(db=self.db, user_id=actor_id, entity="USUARIO", action="ACTUALIZAR", old_value=old, new_value={"nombres": user.nombres, "id_rol": user.id_rol, "activo": user.activo, "password_actualizada": bool(new_password)})
        self.db.commit()
        self.db.refresh(user)
        return user

    def list_roles(self):
        return self.roles.list()

    def get_parameters(self) -> GeneralParameter:
        item = self.parameters.get_singleton()
        if item is None:
            item = GeneralParameter(id_parametro=1, nombre_comercial="Minimercado")
            self.db.add(item)
            self.db.commit()
            self.db.refresh(item)
        return item

    def update_parameters(self, data: GeneralParameterUpdate, actor_id: int) -> GeneralParameter:
        values = data.model_dump(exclude_unset=True)
        if values.get("ruc_local") and not validate_ecuadorian_ruc(values["ruc_local"]):
            raise BusinessRuleError("El RUC del local no es válido.")
        item = self.get_parameters()
        old = {key: str(getattr(item, key)) for key in values}
        for key, value in values.items():
            if value is not None:
                setattr(item, key, value)
        new = {key: str(getattr(item, key)) for key in values}
        record_audit(db=self.db, user_id=actor_id, entity="PARAMETRO_GENERAL", action="ACTUALIZAR", old_value=old, new_value=new)
        self.db.commit()
        self.db.refresh(item)
        return item
