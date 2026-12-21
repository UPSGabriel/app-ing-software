# Sistema de Gestión de Minimercado (SGM v1.0)

Backend REST para un minimercado de un solo local en red LAN. El desarrollo sigue la SRS T02.01, la SDD T02.02 y la consigna de construcción T02.03. Esta entrega cubre el backend: la interfaz visual POS, los atajos de teclado y la validación de periféricos físicos se deben completar/probar en el cliente correspondiente; Swagger es la interfaz disponible para validar esta API.

## Stack seleccionado

FastAPI, Python 3.13, PostgreSQL 16, SQLAlchemy 2, Alembic, Pydantic, JWT, Argon2, Pytest, Ruff y Docker Compose. Swagger/OpenAPI y ReDoc documentan los servicios.

La decisión está registrada en docs/architecture/decisions/ADR-001-stack.md.

## Arquitectura y alcance

El backend es un monolito modular con separación Model, Repository, Service y Router/Controller. Incluye configuración/RBAC, consulta administrativa de auditoría, catálogo, proveedores/compras, inventario, POS, caja, clientes y reportes.

Las ventas y recepciones usan transacciones PostgreSQL. El dinero se calcula con Decimal/NUMERIC. Los movimientos y la auditoría son de solo inserción; las compras permiten anulación controlada y filtros por estado/documento; los turnos cerrados y comprobantes confirmados o cancelados tienen protecciones en base de datos.

## Documentación

- docs/architecture/overview.md — arquitectura y secuencia de venta.
- docs/architecture/class-diagram.md — diagrama UML de clases y capas.
- docs/architecture/data-model.md — diagrama ER y reglas de integridad.
- docs/architecture/decisions/ADR-001-stack.md — decisión tecnológica.
- docs/requirements/traceability.md — trazabilidad RF/RNF.
- docs/api/endpoints.md — catálogo de endpoints.
- docs/operations/manual-administrador.md — manual Administrador.
- docs/operations/manual-cajero.md — manual Cajero.
- docs/operations/manual-bodeguero.md — manual Bodeguero.
- docs/operations/manual-instalacion.md — instalación, respaldo y restauración.
- docs/operations/atajos-caja.md — propuesta de atajos POS.
- docs/testing/acceptance-plan.md — plan de pruebas.
- docs/team/contribution-plan.md — distribución del grupo.
- docs/ai/registro-uso-ia.md — anexo de uso de IA.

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

El script crea .env si no existe y reemplaza secretos vacíos o de ejemplo por valores aleatorios, construye PostgreSQL y FastAPI, aplica migraciones y prepara el Administrador inicial. El contenedor de la API se ejecuta con un usuario no privilegiado.

- Swagger local: http://localhost:8000/docs
- ReDoc local: http://localhost:8000/redoc
- Health: http://localhost:8000/api/v1/health
- Desde otra estación LAN: http://IP_DEL_SERVIDOR:8000/docs

El puerto 8000 de la API debe permitirse solo en el perfil de red privada del firewall de Windows. PostgreSQL queda enlazado a 127.0.0.1 y no debe exponerse a la LAN. Si se integra un frontend en otro equipo, configurar sus orígenes exactos en CORS_ORIGINS dentro de .env.

## Scripts Windows

- scripts/start.ps1: inicia el sistema y crea el Administrador inicial.
- scripts/stop.ps1: detiene contenedores sin borrar datos.
- scripts/logs.ps1: muestra registros.
- scripts/test.ps1: aplica migraciones, ejecuta Pytest y Ruff.
- scripts/backup_db.ps1: genera respaldo PostgreSQL en BACKUP_DIR.
- scripts/restore_db.ps1: restaura respaldo con confirmación.
- scripts/install_backup_task.ps1: programa respaldo diario a las 02:00.

Los respaldos deben conservarse durante siete años. El objetivo de recuperación menor a 30 minutos debe demostrarse con una restauración cronometrada.

## Periféricos

El lector USB se comporta como teclado HID y consulta /catalog/products/lookup. La impresora y el cajón requieren un agente local ESC/POS compatible, configurado mediante PRINT_AGENT_URL. La impresión física permanece pendiente hasta probar el hardware.

## Calidad y seguridad

Ejecutar .\scripts\test.ps1 con los contenedores activos. No subir .env, contraseñas ni tokens. Cambiar secretos y credenciales de desarrollo antes de cualquier despliegue real. Usar HTTPS y reglas de firewall apropiadas en la LAN.

## Estado

La rama feat/fastapi-backend contiene una implementación amplia y documentación de soporte. Debe permanecer en revisión hasta ejecutar pruebas, completar aceptación con el grupo y verificar periféricos, rendimiento, disponibilidad y recuperación de respaldos.
