# Matriz de trazabilidad SRS - SGM v1.0

Esta matriz relaciona los requisitos funcionales con el módulo y los servicios/endpoints implementados. La aceptación final requiere ejecutar los casos de prueba descritos en docs/testing/acceptance-plan.md.

| Requisito | Implementación principal | Estado de revisión |
|---|---|---|
| RF-01 Usuarios, roles y permisos | configuration: login, JWT, Argon2, RBAC | Implementado; probar roles |
| RF-02 Productos y datos de venta | catalog: productos, código único, IVA y stock mínimo | Implementado; probar CRUD |
| RF-03 Categorías | catalog: categorías e inactivación controlada | Implementado; probar restricción |
| RF-04 Parámetros del local | configuration: RUC, IVA, descuentos, alertas y ticket | Implementado; probar actualización parcial |
| RF-05 Proveedores | suppliers: alta, edición e inactivación | Implementado; probar RUC |
| RF-06 Compras | suppliers: pedido/factura, detalle, IVA y estado | Implementado; probar totales |
| RF-07 Historial de compras | filtros por proveedor, fechas y producto | Implementado; probar filtros |
| RF-08 Alertas | inventory: stock bajo y caducidad configurable | Implementado; probar fechas |
| RF-09 Recepción y lotes | suppliers.receive: recepción parcial/completa y lotes | Implementado; probar parciales |
| RF-10 Ajustes y mermas | inventory.adjust: autorización administrativa y auditoría | Implementado; probar stock |
| RF-11 Etiquetas | inventory: datos de etiqueta y envío ESC/POS | API lista; periférico pendiente |
| RF-12 Búsqueda POS | catalog.products.lookup por código o nombre; cantidad decimal | Implementado; probar lector HID |
| RF-13 Ventas en espera | sales: suspender, recuperar y cancelar borradores antes del cierre | Implementado; probar mismo turno y bloqueo de cierre |
| RF-14 Promociones y descuentos | sales: 2x1, 3x2, porcentaje, combo y autorización | Implementado; probar escenarios |
| RF-15 Comprobante | secuencial, IVA, pagos, vuelto y reimpresión COPIA | API lista; impresión física pendiente |
| RF-16 Anulación | sales.void: motivo, reverso de stock y auditoría | Implementado; probar flujo |
| RF-17 Apertura/cierre de caja | cash: turnos por usuario y caja | Implementado; probar concurrencia |
| RF-18 Ingresos/egresos | cash: movimientos y límite de efectivo | Implementado; probar arqueo |
| RF-19 Pagos mixtos | sales.confirm: efectivo, tarjeta y transferencia | Implementado; probar vuelto |
| RF-20 Arqueo | cash.close_shift: denominaciones y diferencias | Implementado; probar diferencias |
| RF-21 Clientes | customers: cédula/RUC/pasaporte y consumidor final | Implementado; probar validadores |
| RF-22 Historial/preferencias | customers.history: compras, gasto y categoría preferida | Implementado; probar datos |
| RF-23 Reporte inventario | reports.inventory: CSV, XLSX y PDF | Implementado; revisar formato |
| RF-24 Reporte ventas | reports.sales: fechas, categoría, producto, cajero, IVA y margen con costo histórico de venta | Implementado; validar cálculo |
| RF-25 Reporte caja | reports.cash-shifts: pagos, movimientos, tickets y diferencias por medio | Implementado; validar anulaciones |
| RF-26 Clientes frecuentes | reports.frequent-customers: visitas, monto, ticket y categoría preferida | Implementado; validar ranking |

## Requisitos no funcionales

| Requisito | Medida incorporada | Evidencia pendiente |
|---|---|---|
| RNF-01 a RNF-11 | Revisar contra el texto íntegro de la SRS y ejecutar pruebas de aceptación correspondientes | Completar mediciones y evidencias |
| RNF-12 Retención de información por 7 años | Registros operativos y auditoría no se eliminan desde la API; política de respaldo documentada | Definir custodio, almacenamiento y verificación de retención |
| RNF-13 Respaldo diario y recuperación menor a 30 minutos | scripts de respaldo/restauración y tarea programada Windows | Ejecutar prueba cronometrada de restauración |
| RNF-14 Precisión decimal | Decimal, NUMERIC, cantidades 3 decimales, costos 4 e importes 2 | Pruebas de redondeo en operaciones completas |
| RNF-15 Arquitectura por capas | Model, Repository, Service y Router | Revisión del grupo |
| RNF-16 Licencias libres | Dependencias open source | Adjuntar inventario/licencias a la entrega |
| RNF-17 Disponibilidad | Docker restart, health checks y endpoint health | La disponibilidad objetivo requiere medición en el local; no se presume garantizada |
| RNF-18 Seguridad | Argon2, JWT, bloqueo tras 5 intentos por 10 minutos y expiración de sesión administrativa por inactividad | Pruebas de seguridad y configuración HTTPS |
| RNF-19 Auditoría inmutable | Trigger PostgreSQL bloquea UPDATE/DELETE de auditoría y movimientos críticos | Prueba de integración contra PostgreSQL |
| RNF-20 Parámetros configurables | IVA, límite de descuento y alerta de caducidad en tabla de parámetros | Probar cambios sin recompilar |
| RNF-21 Manuales | Guía operativa por rol en docs/operations/manual.md | Completar capturas y atajos con interfaz definitiva |

**Importante:** “Implementado” significa que existe código en la rama de trabajo; no equivale a aceptación. Los estados de periféricos, disponibilidad, recuperación y pruebas físicas permanecen pendientes hasta obtener evidencia real.
