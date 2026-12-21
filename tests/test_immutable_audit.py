from uuid import uuid4

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import DBAPIError

from app.db.session import SessionLocal
from app.modules.configuration.models import AuditLog, Role, User


def test_audit_rows_cannot_be_updated_or_deleted() -> None:
    db = SessionLocal()
    suffix = uuid4().hex[:8]
    try:
        role = Role(nombre=f"TEST_{suffix}", permisos_json={"permissions": []}, activo=True)
        db.add(role)
        db.flush()
        user = User(
            id_rol=role.id_rol,
            cedula=f"99{suffix[:8]}",
            nombres="Usuario de prueba",
            username=f"test_{suffix}",
            password_hash="not-a-real-password-hash",
            activo=True,
        )
        db.add(user)
        db.flush()
        audit = AuditLog(
            id_usuario=user.id_usuario,
            entidad="TEST",
            accion="CREAR",
            valor_nuevo='{"test": true}',
        )
        db.add(audit)
        db.commit()
        audit_id = audit.id_auditoria

        with pytest.raises(DBAPIError):
            db.execute(update(AuditLog).where(AuditLog.id_auditoria == audit_id).values(motivo="alterado"))
            db.commit()
        db.rollback()

        audit_row = db.scalar(select(AuditLog).where(AuditLog.id_auditoria == audit_id))
        assert audit_row is not None
        assert audit_row.motivo is None
    finally:
        db.rollback()
        db.close()
