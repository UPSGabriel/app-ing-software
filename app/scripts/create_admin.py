from getpass import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.core.validators import validate_ecuadorian_cedula
from app.db.session import SessionLocal
from app.modules.configuration.models import GeneralParameter, Role, User
from app.modules.customers.models import Customer

ROLE_PERMISSIONS = {
    "ADMINISTRADOR": ["*"],
    "CAJERO": ["sales:read", "sales:write", "cash:read", "cash:write", "customers:read", "customers:write", "catalog:read"],
    "BODEGUERO": ["inventory:read", "inventory:write", "suppliers:read", "suppliers:write", "purchases:read", "purchases:write", "catalog:read", "catalog:write"],
    "CONTADOR": ["reports:read", "sales:read", "cash:read", "purchases:read", "inventory:read", "customers:read"],
}


def main() -> None:
    db = SessionLocal()
    try:
        for name, permissions in ROLE_PERMISSIONS.items():
            role = db.scalar(select(Role).where(Role.nombre == name))
            if role is None:
                db.add(Role(nombre=name, permisos_json={"permissions": permissions}, activo=True))
            else:
                role.permisos_json = {"permissions": permissions}
                role.activo = True
        db.commit()

        consumer = db.scalar(select(Customer).where(Customer.consumidor_final.is_(True)))
        if consumer is None:
            db.add(Customer(
                tipo_doc="CONSUMIDOR_FINAL",
                identificacion="9999999999999",
                nombres_razon_social="CONSUMIDOR FINAL",
                consumidor_final=True,
            ))
        parameters = db.get(GeneralParameter, 1)
        if parameters is None:
            db.add(GeneralParameter(
                id_parametro=1,
                nombre_comercial="Minimercado",
                tasa_iva="15.00",
                max_desc_cajero="5.00",
                dias_alerta_caducidad=15,
                secuencial_ticket=1,
            ))
        db.commit()

        admin_role = db.scalar(select(Role).where(Role.nombre == "ADMINISTRADOR"))
        existing = db.scalar(select(User).where(User.id_rol == admin_role.id_rol))
        if existing:
            print(f"Ya existe un usuario administrador: {existing.username}")
            return

        cedula = input("Cédula del administrador (10 dígitos): ").strip()
        if not validate_ecuadorian_cedula(cedula):
            raise SystemExit("La cédula no es válida.")
        nombres = input("Nombres completos: ").strip()
        username = input("Nombre de usuario: ").strip().lower()
        password = getpass("Contraseña (mínimo 8 caracteres): ")
        confirm = getpass("Repita la contraseña: ")
        if len(password) < 8 or password != confirm:
            raise SystemExit("La contraseña no cumple el mínimo o no coincide.")
        if db.scalar(select(User).where(User.username == username)) or db.scalar(select(User).where(User.cedula == cedula)):
            raise SystemExit("El usuario o la cédula ya existen.")
        db.add(User(id_rol=admin_role.id_rol, cedula=cedula, nombres=nombres, username=username, password_hash=hash_password(password), activo=True))
        db.commit()
        print("Administrador inicial creado correctamente.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
