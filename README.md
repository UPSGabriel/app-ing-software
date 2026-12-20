# Sistema de Gestión de Minimercado (SGM v1.0)

Backend REST del proyecto académico de Ingeniería de Software, Grupo 01. La fuente de verdad funcional es la SRS T02.01 y el diseño se rige por la SDD T02.02.

## Stack seleccionado

FastAPI, Python 3.11+, PostgreSQL, SQLAlchemy 2, Alembic, Pydantic, PyJWT, pwdlib/Argon2 y Pytest. La selección está registrada en `docs/architecture/decisions/ADR-001-stack.md`.

## Arquitectura

Cada módulo separa **Model**, **Repository**, **Service** y **Router/Controller**. Los routers manejan HTTP, los servicios concentran reglas del negocio, los repositorios encapsulan persistencia y los modelos describen las entidades. Las operaciones críticas se implementarán con transacciones ACID y tipos `Decimal`/`NUMERIC`.

La aplicación está diseñada para un minimercado de un solo local en red LAN. Se excluyen nómina, e-commerce, multi-sucursal y contabilidad general completa, fuera del alcance SGM v1.0.

## Requisitos

- Python 3.11 o superior.
- Docker Desktop y Docker Compose.
- Git.

## Configuración (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
docker compose up -d db
uvicorn app.main:app --reload
```

Swagger: `http://127.0.0.1:8000/docs`; ReDoc: `/redoc`; OpenAPI: `/openapi.json`.

## Endpoints iniciales

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Metadatos de la API |
| GET | `/api/v1/health` | Estado de disponibilidad |
| GET | `/api/v1/catalog/categories` | Listar categorías |
| POST | `/api/v1/catalog/categories` | Crear categoría |
| GET | `/api/v1/catalog/products` | Listar productos |
| POST | `/api/v1/catalog/products` | Crear producto |

Los endpoints de catálogo necesitan PostgreSQL. La configuración de migraciones y el resto de módulos se completarán antes de considerar lista la aplicación.

## Pruebas y calidad

```powershell
pytest
ruff check .
```

Cada módulo se declarará completo únicamente después de contar con migraciones, pruebas, manejo de errores y trazabilidad hacia los RF/RNF de la SRS.

## Seguridad y operación

No subir `.env`, contraseñas, tokens ni claves reales. Antes de despliegue se configurarán secretos robustos, HTTPS en LAN, respaldos y políticas de acceso. Los periféricos ESC/POS y el cajón monedero se integrarán mediante un adaptador local desacoplado; el backend no asumirá acceso directo al hardware del cliente.

## Estado de implementación

Base FastAPI, configuración, SQLAlchemy, modelos iniciales de catálogo/proveedores y endpoints iniciales de catálogo. La implementación funcional restante está organizada en los Issues del repositorio.
