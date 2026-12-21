# Sistema de Gestión de Minimercado (SGM v1.0)

Backend REST para un minimercado de un solo local en red LAN. El desarrollo sigue la SRS T02.01, la SDD T02.02 y la consigna de construcción T02.03.

## Stack seleccionado

FastAPI, Python 3.13, PostgreSQL 16, SQLAlchemy 2, Alembic, Pydantic, JWT, Argon2, Pytest, Ruff y Docker Compose. Swagger/OpenAPI y ReDoc documentan los servicios.

La decisión está registrada en docs/architecture/decisions/ADR-001-stack.md.

## Arquitectura y alcance

El backend es un monolito modular con separación Model, Repository, Service y Router/Controller. Incluye configuración/RBAC, catálogo, proveedores/compras, inventario, POS, caja, clientes y reportes.

Las ventas y recepciones usan transacciones PostgreSQL. El dinero se calcula con Decimal/NUMERIC. Los movimientos y la auditoría son de solo inserción; los turnos cerrados y comprobantes confirmados tienen protecciones en base de datos.

Consulta:
- docs/architecture/overview.md
- docs/requirements/traceability.md
- docs/api/endpoints.md
- docs/operations/manual.md
- docs/testing/acceptance-plan.md
- docs/team/contribution-plan.md
- docs/ai/registro-uso-ia.md

## Requisitos

- Windows 10/11.
- Docker Desktop con Docker Compose.
- Git.
- PowerShell 5.1 o superior.

No es necesario instalar dependencias de Python en Windows: Docker instala el entorno.

## Inicio rápido

~~~powershell
git clone https://github.com/UPSGabriel/app-ing-software.git
cd app-ing-software
git switch feat/fastapi-backend
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\start.ps1
~~~

El script crea .env si no existe, construye PostgreSQL y FastAPI, aplica migraciones y prepara el Administrador inicial.

- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/api/v1/health

## Scripts Windows

- scripts/start.ps1: inicia el sistema y crea el administrador inicial.
- scripts/stop.ps1: detiene contenedores sin borrar datos.
- scripts/logs.ps1: muestra registros.
- scripts/test.ps1: ejecuta Pytest y Ruff.
- scripts/backup_db.ps1: genera respaldo PostgreSQL.
- scripts/restore_db.ps1: restaura respaldo con confirmación.
- scripts/install_backup_task.ps1: programa respaldo diario a las 02:00.

Los respaldos deben conservarse durante siete años. El objetivo de recuperación debe demostrarse con una restauración cronometrada; no se presume cumplido por tener un script.

## Periféricos

El lector USB se comporta como teclado HID y consulta /catalog/products/lookup. La impresora y el cajón requieren un agente local ESC/POS compatible, configurado mediante PRINT_AGENT_URL. La impresión física permanece pendiente hasta probar el hardware.

## Calidad y seguridad

Ejecutar .\scripts\test.ps1 con los contenedores activos. No subir .env, contraseñas ni tokens. Cambiar secretos y credenciales de desarrollo antes de cualquier despliegue real. Usar HTTPS y reglas de firewall apropiadas en la LAN.

## Estado

La rama feat/fastapi-backend contiene una primera implementación amplia y su documentación. Debe permanecer en revisión hasta ejecutar pruebas, completar aceptación con el grupo y verificar periféricos y recuperación de respaldos.
