# Sistema de Gestión de Minimercado (SGM v1.0)

Backend REST para un minimercado de un solo local en red LAN. El desarrollo sigue la SRS T02.01, la SDD T02.02 y la consigna de construcción T02.03.

## Stack seleccionado

- FastAPI y Python 3.13.
- PostgreSQL 16 y SQLAlchemy 2.
- Alembic para migraciones.
- Pydantic para contratos y validación.
- JWT, Argon2 y RBAC para seguridad.
- Pytest y Ruff para calidad.
- Docker Compose para ejecutar API y base de datos.
- OpenAPI/Swagger y ReDoc para documentar los servicios.

La decisión técnica está registrada en docs/architecture/decisions/ADR-001-stack.md.

## Arquitectura

Cada módulo separa Model, Repository, Service y Router/Controller. Los routers gestionan HTTP, los servicios concentran reglas de negocio, los repositorios encapsulan consultas y persistencia y los modelos describen las entidades.

Las operaciones de venta y recepción de mercadería se ejecutan con transacciones PostgreSQL. Los importes utilizan Decimal y NUMERIC. Los movimientos, pagos y auditoría son de solo inserción; los turnos cerrados y comprobantes confirmados quedan protegidos mediante triggers.

## Requisitos

- Windows 10/11.
- Docker Desktop con Docker Compose.
- Git.
- PowerShell 5.1 o superior.

No es necesario instalar dependencias de Python en Windows: la imagen Docker instala el entorno del backend.

## Inicio rápido en Windows

Clonar el repositorio y entrar en la carpeta:

~~~powershell
git clone https://github.com/UPSGabriel/app-ing-software.git
cd app-ing-software
git switch feat/fastapi-backend
~~~

Abrir Docker Desktop y ejecutar:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\start.ps1
~~~

El script crea .env si no existe, construye los contenedores, espera a PostgreSQL y a la API, aplica migraciones y solicita crear el primer usuario Administrador.

URLs locales:

- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Estado: http://localhost:8000/api/v1/health

## Operación básica

1. Iniciar sesión en Swagger mediante POST /api/v1/auth/login.
2. Crear categorías y productos en Catálogo.
3. Registrar proveedores y compras; registrar recepción para crear lotes y actualizar stock.
4. Abrir un turno en Caja antes de vender.
5. Buscar productos por código de barras o nombre; las cantidades admiten fracciones para kg y litro.
6. Crear un borrador POS, suspenderlo si hace falta y confirmarlo con uno o varios medios de pago.
7. Consultar o imprimir el ticket. La impresión física requiere configurar un agente local ESC/POS.
8. Cerrar caja registrando las denominaciones y valores contados.
9. Consultar reportes de inventario, ventas, caja y clientes frecuentes; exportar a CSV, XLSX o PDF.

## Scripts Windows

- scripts/start.ps1: construir e iniciar PostgreSQL y la API, aplicar migraciones y preparar el administrador.
- scripts/stop.ps1: detener los contenedores conservando el volumen de datos.
- scripts/logs.ps1: consultar registros en vivo.
- scripts/test.ps1: ejecutar Pytest y Ruff dentro del contenedor.
- scripts/backup_db.ps1: crear un respaldo PostgreSQL en formato custom.
- scripts/restore_db.ps1: restaurar un respaldo después de una confirmación explícita.
- scripts/install_backup_task.ps1: programar respaldos diarios a las 02:00.

Los respaldos se guardan en la carpeta backups y deben conservarse durante siete años según la política definida para el proyecto. La restauración debe probarse periódicamente y documentarse; la existencia del script no demuestra por sí sola el cumplimiento del tiempo objetivo de recuperación.

## Periféricos

El lector de códigos de barras USB funciona como teclado HID: el puesto de venta envía el código leído al endpoint de búsqueda de productos. La impresora térmica y el cajón monedero se conectan mediante un agente local ESC/POS. Configurar PRINT_AGENT_URL en .env cuando ese agente esté disponible. El backend no afirma imprimir físicamente si el agente no está configurado y responde correctamente.

## Pruebas

~~~powershell
.\scripts\test.ps1
~~~

El workflow de GitHub Actions aplica migraciones sobre PostgreSQL, ejecuta Ruff y Pytest en cada actualización compatible con el flujo de integración.

## Seguridad

No subir .env, contraseñas, tokens ni claves reales. Cambiar SECRET_KEY y credenciales por valores robustos antes de cualquier despliegue real. La contraseña de PostgreSQL incluida en el ejemplo es únicamente para desarrollo local. Usar HTTPS y reglas de firewall apropiadas en la LAN.

## Estado

La rama feat/fastapi-backend contiene la implementación inicial de configuración, catálogo, proveedores, compras, inventario, POS, caja, clientes, reportes, exportaciones, impresión desacoplada, scripts operativos y pruebas. El sistema debe considerarse en revisión hasta ejecutar las pruebas, completar pruebas de aceptación con el grupo y verificar la operación física de los periféricos.
