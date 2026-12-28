import json
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.modules.configuration.repository import AuditRepository

LOCAL_TIMEZONE = ZoneInfo("America/Guayaquil")


class AuditService:
    def __init__(self, db: Session) -> None:
        self.repo = AuditRepository(db)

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
            raise BusinessRuleError("La fecha final no puede ser anterior a la inicial.")

        start_at = datetime.combine(start_date, time.min, tzinfo=LOCAL_TIMEZONE) if start_date else None
        end_at = datetime.combine(end_date, time.max, tzinfo=LOCAL_TIMEZONE) if end_date else None
        rows = self.repo.list_history(entity, action, user_id, start_at, end_at, offset, limit)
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
