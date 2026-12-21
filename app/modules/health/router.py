from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["Sistema"])


@router.get("", summary="Comprobar disponibilidad de la API")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "sgm-api"}
