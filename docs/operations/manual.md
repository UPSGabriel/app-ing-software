# Manual operativo inicial del SGM

Este documento resume la operación. Para instrucciones por perfil, consultar:

- docs/operations/manual-administrador.md
- docs/operations/manual-cajero.md
- docs/operations/manual-bodeguero.md
- docs/operations/manual-instalacion.md
- docs/operations/atajos-caja.md (propuesta para el cliente POS; aún no implementada)

## 1. Iniciar el sistema

1. Abrir Docker Desktop y esperar que indique que el motor está activo.
2. Abrir PowerShell en la carpeta del repositorio.
3. Ejecutar:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\start.ps1
~~~

4. En el primer inicio, crear el Administrador cuando el script lo solicite.
5. Abrir http://localhost:8000/docs.

El script crea la configuración local, inicia PostgreSQL y FastAPI, aplica migraciones y prepara los datos iniciales. No ejecutar docker compose down -v: esa opción elimina el volumen y los datos.

## 2. Acceso y roles

| Rol | Uso principal |
|---|---|
| Administrador | Configuración, usuarios, permisos, anulaciones, ajustes y reportes |
| Cajero | Turno de caja, ventas, pagos, clientes y tickets |
| Bodeguero | Productos, proveedores, compras, recepción, lotes, alertas y etiquetas |
| Contador | Consultas de ventas, inventario, caja, compras y reportes |

La API aplica permisos en servidor; ocultar botones en una interfaz no sustituye la autorización.

## 3. Documentación API

Iniciar sesión en POST /api/v1/auth/login. En Swagger, usar Authorize y proporcionar las credenciales. Los endpoints y esquemas se describen en docs/api/endpoints.md.

## 4. Respaldo y restauración

Definir BACKUP_DIR en .env. Ejecutar .\scripts\backup_db.ps1 para crear un respaldo y .\scripts\install_backup_task.ps1 para programar la tarea diaria. Restaurar con .\scripts\restore_db.ps1 -BackupFile "nombre_archivo.dump". La restauración reemplaza los datos actuales y exige confirmación.

Conservar respaldos por siete años. Probar la restauración en un entorno controlado y medir el tiempo; no asumir que el objetivo de recuperación se cumple hasta demostrarlo.

## 5. Detener el sistema

~~~powershell
.\scripts\stop.ps1
~~~

Este comando detiene los contenedores, pero conserva el volumen de PostgreSQL. No borrar volúmenes ni carpetas de respaldo sin autorización.

## 6. Periféricos

La API usa un agente local compatible con ESC/POS. Instalar y configurar ese agente en el puesto de impresión y definir PRINT_AGENT_URL en .env. Reiniciar el servicio después de cambiar la variable. El protocolo exacto del agente y los comandos de corte/apertura deben verificarse con el modelo físico de impresora y cajón.
