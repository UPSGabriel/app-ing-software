# Manual operativo inicial del SGM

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

Iniciar sesión en POST /api/v1/auth/login con usuario y contraseña. En Swagger, usar el botón Authorize y proporcionar las credenciales. La API aplica permisos en servidor; ocultar botones en una interfaz no sustituye la autorización.

## 3. Configuración inicial (Administrador)

1. Consultar GET /api/v1/parameters.
2. Actualizar nombre comercial, RUC, dirección, teléfono, IVA, límite de descuento de cajero, días de alerta y texto de pie de ticket.
3. Crear las cuentas necesarias en POST /api/v1/users y asignar el rol correcto.
4. Entregar credenciales por un canal seguro; no compartir una cuenta entre cajeros.

## 4. Productos y categorías

1. Crear categoría con POST /api/v1/catalog/categories.
2. Crear producto con POST /api/v1/catalog/products.
3. Registrar código de barras único, unidad (unidad, kg o litro), costo, precio, tarifa IVA y stock mínimo.
4. Consultar por código o nombre en GET /api/v1/catalog/products/lookup.
5. La inactivación de una categoría con productos activos se rechaza.

## 5. Proveedores y compras (Bodeguero)

1. Registrar proveedor en POST /api/v1/suppliers.
2. Crear compra en POST /api/v1/purchases con proveedor, factura, fecha y detalle.
3. Registrar recepción en POST /api/v1/purchases/{id}/receive.
4. Para productos perecibles, indicar fecha de caducidad.
5. Consultar historial en GET /api/v1/purchases usando filtros por proveedor, fechas o producto.

Una compra pendiente no aumenta existencias. El stock se incrementa por la cantidad realmente recibida y se registra un lote.

## 6. Inventario y etiquetas

- Consultar alertas en GET /api/v1/inventory/alerts.
- Consultar movimientos en GET /api/v1/inventory/movements.
- Ajustes y mermas requieren Administrador y motivo.
- Preparar etiqueta en GET /api/v1/inventory/products/{id}/label.
- Enviar etiqueta a impresión en POST /api/v1/inventory/products/{id}/label/print.

## 7. Venta POS (Cajero)

1. Abrir turno en POST /api/v1/cash/shifts/open.
2. Buscar producto por código de barras o nombre. El lector USB se comporta como teclado: el código leído se envía al endpoint de búsqueda.
3. Crear borrador con POST /api/v1/sales.
4. Si el cliente debe esperar, suspender el borrador con POST /api/v1/sales/{id}/suspend; recuperarlo con /resume. Si no se cobrará, cancelarlo con /cancel antes de cerrar el turno.
5. Confirmar pago con POST /api/v1/sales/{id}/confirm. Se admiten pagos combinados; el vuelto se calcula sobre el efectivo.
6. Consultar ticket con GET /api/v1/sales/{id}/ticket.
7. Reimprimir como copia usando ?copy=true.
8. La anulación de una venta confirmada requiere Administrador y motivo.

La confirmación descuenta stock por lotes FEFO. Si no existe stock suficiente, la venta no se confirma.

## 8. Caja

- Abrir turno antes de vender.
- Registrar ingresos y egresos con concepto.
- Al cierre, ingresar cantidades por denominación, tarjeta y transferencias.
- Si existe diferencia, escribir una observación.
- Un turno cerrado no se puede reabrir ni modificar. Tampoco se permite cerrar mientras existan ventas en borrador o en espera: deben cobrarse o cancelarse primero.

## 9. Clientes y reportes

- Registrar clientes con identificación válida.
- Consultar historial y productos/categorías frecuentes.
- Los reportes se encuentran en el grupo Reportes de Swagger.
- Los reportes admiten JSON y exportación CSV, XLSX o PDF cuando corresponde.

## 10. Respaldo y restauración

Crear respaldo manual:

~~~powershell
.\scripts\backup_db.ps1
~~~

Programar respaldo diario a las 02:00:

~~~powershell
.\scripts\install_backup_task.ps1
~~~

Restaurar (reemplaza datos actuales y exige confirmación):

~~~powershell
.\scripts\restore_db.ps1 -BackupFile ".\backups\sgm_YYYYMMDD_HHMMSS.dump"
~~~

Conservar respaldos por siete años según la política del proyecto. Probar la restauración en un entorno controlado y medir el tiempo; no asumir que el objetivo de recuperación se cumple hasta demostrarlo.

## 11. Detener el sistema

~~~powershell
.\scripts\stop.ps1
~~~

Este comando detiene los contenedores, pero conserva el volumen de PostgreSQL. No borrar volúmenes ni carpetas de respaldo sin autorización.

## 12. Impresora y cajón monedero

La API usa un agente local compatible con ESC/POS. Instalar y configurar ese agente en el puesto de impresión y definir PRINT_AGENT_URL en .env. Reiniciar el servicio después de cambiar la variable. El protocolo exacto del agente y los comandos de corte/apertura deben verificarse con el modelo físico de impresora y cajón.
