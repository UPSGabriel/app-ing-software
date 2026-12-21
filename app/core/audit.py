import json
from typing import Any

from sqlalchemy.orm import Session

from app.modules.configuration.models import AuditLog


def record_audit(
    db: Session,
    *,
    user_id: int,
    entity: str,
    action: str,
    old_value: Any = None,
    new_value: Any = None,
    reason: str | None = None,
) -> None:
    """Append an audit event; audit records are never updated or physically deleted."""
    db.add(
        AuditLog(
            id_usuario=user_id,
            entidad=entity,
            accion=action,
            valor_anterior=json.dumps(old_value, ensure_ascii=False, default=str) if old_value is not None else None,
            valor_nuevo=json.dumps(new_value, ensure_ascii=False, default=str) if new_value is not None else None,
            motivo=reason,
        )
    )
