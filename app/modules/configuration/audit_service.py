import json
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.configuration.models import AuditLog, User

LOCAL_TIMEZONE = ZoneInfo("America/Guayaquil")


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _decode(value: str | None):
        if value is None:
            return None
        try:
            return json.loads(value)
        except (TypeError, json.JSONDecodeError):
            return value

    def list(
        self,
        entity: str | None = None,
        action: str | None = None,
        user_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[dict]:
        if start_date and end_date and end_date < start_date:
            from app.core.exceptions import BusinessRuleError
            raise BusinessRuleError("La fecha final no puede ser anterior a la inicial.")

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
        if start_date:
            statement = statement.where(
                AuditLog.fecha_hora >= datetime.combine(start_date, time.min, tzinfo=LOCAL_TIMEZONE)
            )
        if end_date:
            statement = statement.where(
                AuditLog.fecha_hora <= datetime.combine(end_date, time.max, tzinfo=LOCAL_TIMEZONE)
            )

        rows = self.db.execute(
            statement
            .order_by(AuditLog.fecha_hora.desc(), AuditLog.id_auditoria.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [
            {
                "id_auditoria": audit.id_auditoria,
                "id_usuario": audit.id_usuario,
                "username": username,
                "nombres": names,
                "fecha_hora": audit.fecha_hora,
                "entidad": audit.entidad,
                "accion": audit.accion,
                "valor_anterior": self._decode(audit.valor_anterior),
                "valor_nuevo": self._decode(audit.valor_nuevo),
                "motivo": audit.motivo,
            }
            for audit, username, names in rows
        ]
