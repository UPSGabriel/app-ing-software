import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import HTTPException

from app.core.config import settings


class LocalEscPosPrintAgent:
    """Adapter for a station-local agent that speaks ESC/POS to the physical printer."""

    def _send(self, job: dict) -> dict:
        if not settings.print_agent_url:
            raise HTTPException(status_code=503, detail="No se configuró PRINT_AGENT_URL para el puente local de impresión.")
        payload = json.dumps(job, ensure_ascii=False, default=str).encode("utf-8")
        request = Request(
            settings.print_agent_url,
            data=payload,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=5) as response:
                if response.status < 200 or response.status >= 300:
                    raise HTTPException(status_code=502, detail="El agente de impresión rechazó el trabajo.")
                body = response.read().decode("utf-8", errors="replace")
                return {"status": "sent", "agent_response": body}
        except HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Error del agente de impresión: HTTP {exc.code}.") from exc
        except (URLError, TimeoutError) as exc:
            raise HTTPException(status_code=503, detail="No se pudo conectar con el agente local de impresión.") from exc

    def send_ticket(self, ticket: dict, open_drawer: bool = False) -> dict:
        return self._send({"job_type": "SALE_TICKET", "ticket": ticket, "open_drawer": open_drawer})

    def send_label(self, label: dict) -> dict:
        return self._send({"job_type": "PRODUCT_LABEL", "label": label})

    def send_label_batch(self, labels: list[dict]) -> dict:
        return self._send({"job_type": "PRODUCT_LABEL_BATCH", "labels": labels})
