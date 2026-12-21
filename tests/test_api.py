from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_and_health_are_public() -> None:
    root = client.get("/")
    health = client.get("/api/v1/health")
    assert root.status_code == 200
    assert root.json()["name"] == "SGM API"
    assert health.status_code == 200
    assert health.json()["status"] == "ok"


def test_openapi_exposes_all_business_modules() -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    expected = [
        "/api/v1/auth/login",
        "/api/v1/catalog/products",
        "/api/v1/catalog/products/lookup",
        "/api/v1/suppliers",
        "/api/v1/purchases",
        "/api/v1/inventory/alerts",
        "/api/v1/inventory/products/{product_id}/label",
        "/api/v1/cash/shifts/open",
        "/api/v1/sales",
        "/api/v1/sales/{sale_id}/ticket",
        "/api/v1/customers",
        "/api/v1/reports/inventory",
    ]
    for path in expected:
        assert path in paths
