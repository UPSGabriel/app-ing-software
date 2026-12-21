# Matriz de trazabilidad SRS - SGM v1.0

La matriz distingue entre código existente y evidencia de aceptación. Los requisitos de interfaz y periféricos se deben validar cuando se integre el cliente POS y se disponga del hardware real.

## Requisitos funcionales

| RF | Implementación principal | Estado/evidencia pendiente |
|---|---|---|
| RF-01 Usuarios, roles y permisos | configuration: login, JWT, Argon2, RBAC | Implementado; probar todos los roles |
| RF-02 Productos y datos de venta | catalog: productos, código único, IVA y stock mínimo | Implementado; probar CRUD |
| RF-03 Categorías | catalog: categorías e inactivación controlada | Implementado; probar restricción |
| RF-04 Parámetros del local | configuration: RUC, IVA, descuentos, alertas y ticket | Implementado; probar actualización |
| RF-05 Proveedores | suppliers: alta, edición e inactivación | Implementado; probar RUC |
| RF-06 Compras | suppliers: documento, detalle, IVA y estado | Implementado; probar totales |
| RF-07 Historial de compras | filtros por proveedor, fechas, estado, número de documento y producto; alerta de variación de costo | Implementado; probar filtros y variación |
| RF-08 Alertas | inventory: stock bajo y caducidad configurable | Implementado; probar fechas |
| RF-09 Recepción y lotes | recepción parcial/completa, lote, caducidad y ubicación | Implementado; probar parciales |
| RF-10 Ajustes y mermas | ajuste con autorización administrativa y auditoría | Implementado; probar stock |
| RF-11 Etiquetas | selección manual por productos, categoría o compra recibida; copias por producto; vista previa y envío de lote ESC/POS | API de lote lista; impresora/agente físico pendiente |
| RF-12 Búsqueda POS | búsqueda por código o nombre; cantidades decimales | Implementado; probar lector HID |
| RF-13 Ventas en espera | suspender, recuperar y cancelar borradores antes del cierre | Implementado; probar mismo turno |
| RF-14 Promociones y descuentos | 2x1, 3x2, porcentaje, combo y autorización | Implementado; probar escenarios y reglas aprobadas |
| RF-15 Comprobante | secuencial, IVA, pagos, vuelto y reimpresión COPIA | API lista; impresión física pendiente |
| RF-16 Anulación | motivo, reverso de stock, auditoría y ajuste de efectivo cuando corresponde el mismo día | Implementado; probar turno abierto, cierre del mismo día y reembolso posterior |
| RF-17 Apertura/cierre de caja | turnos por usuario/caja y protección al cerrar | Implementado; probar concurrencia |
| RF-18 Ingresos/egresos | movimientos y límite de efectivo disponible | Implementado; probar arqueo |
| RF-19 Pagos mixtos | efectivo, tarjeta, transferencia y vuelto | Implementado; probar combinaciones |
| RF-20 Arqueo | denominaciones y diferencias por medio de pago | Implementado; probar diferencias |
| RF-21 Clientes | cédula/RUC/pasaporte, nombres, contacto, dirección y consumidor final | Implementado; probar validadores y actualización de dirección |
| RF-22 Historial/preferencias | compras, gasto y categoría preferida | Implementado; probar datos |
| RF-23 Reporte inventario | CSV, XLSX y PDF | Implementado; revisar archivos |
| RF-24 Reporte ventas | fechas, categoría, producto, cajero, IVA, margen con costo histórico y orden por unidades/ingresos | Implementado; validar cálculo y ordenamiento |
| RF-25 Reporte caja | pagos, movimientos, comprobantes emitidos/anulados y diferencias | Implementado; validar arqueo |
| RF-26 Clientes frecuentes | visitas, monto, ticket y categoría preferida | Implementado; validar ranking |

## Requisitos no funcionales

| RNF | Requisito y medida | Evidencia pendiente / límite |
|---|---|---|
| RNF-01 | Búsqueda de producto indexada por código de barras y nombre; paginación | Medir menos de 1 s con tres puestos simultáneos |
| RNF-02 | Confirmación de venta y generación de datos de ticket en una transacción | Medir menos de 2 s; impresión física se mide aparte |
| RNF-03 | Consultas de reportes con filtros e índices | Medir menos de 4 s con 50.000 líneas y tres solicitudes concurrentes |
| RNF-04 | Manuales por rol y contratos de API documentados | La capacitación de un cajero nuevo requiere validar la interfaz final |
| RNF-05 | API acepta operación POS y lector USB como entrada HID del cliente | Operación sin mouse depende de la interfaz POS, fuera del backend |
| RNF-06 | Mensajes de validación y negocio en español con explicación de la causa | Revisar consistencia y textos con usuarios de prueba |
| RNF-07 | API independiente de resolución de pantalla | Requisito visual 1366x768 corresponde al frontend, no a esta entrega backend |
| RNF-08 | Adaptador ESC/POS desacoplado y operación en LAN | Probar lector, impresora y cajón monedero físicos; agente aún requiere configuración |
| RNF-09 | Exportación CSV UTF-8, XLSX y PDF | Abrir y validar los tres formatos con datos reales |
| RNF-10 | PostgreSQL y FastAPI operan localmente en Docker dentro de la LAN | Confirmar operación desconectando Internet después de descargar imágenes y dependencias |
| RNF-11 | Entidades SRS, claves foráneas, unicidad, restricciones y borrado restringido | Comparar el esquema desplegado con el modelo ER y probar integridad |
| RNF-12 | La API no ofrece purga de historia; respaldos se conservan según política de siete años | Definir custodio, ubicación externa y verificación periódica |
| RNF-13 | Respaldo diario a las 02:00, carpeta configurable mediante BACKUP_DIR y script de restauración | Ejecutar tarea programada y medir restauración menor a 30 minutos |
| RNF-14 | Decimal/NUMERIC: costos internos con cuatro decimales e importes finales con dos | Ejecutar pruebas de redondeo en compra, venta, IVA y vuelto |
| RNF-15 | Model, Repository, Service y Router/Controller separados por módulo | Revisión de arquitectura y dependencias |
| RNF-16 | Dependencias de código abierto | Adjuntar inventario y licencias de dependencias a la entrega |
| RNF-17 | Transacciones ACID, health checks y reinicio de contenedores | La disponibilidad objetivo del 99,5% requiere monitoreo en el local; no se presume demostrada |
| RNF-18 | Argon2, bloqueo tras cinco intentos fallidos durante diez minutos, JWT revocable y cierre administrativo por inactividad | Pruebas de seguridad y configuración HTTPS/firewall |
| RNF-19 | Auditoría de anulaciones, ajustes, cambios de precio y descuentos autorizados; tablas críticas append-only y consulta administrativa filtrable | Probar triggers y consulta directamente en PostgreSQL |
| RNF-20 | IVA, máximo de descuento, alertas y datos de ticket configurables sin recompilar | Probar cambios desde el endpoint de parámetros |
| RNF-21 | Manuales de Administrador, Cajero y Bodeguero, guía de instalación y hoja propuesta de atajos | Capturas y atajos deben validarse con el frontend definitivo |

**Criterio de aceptación:** un requisito no se considera aprobado solo porque exista código. Se debe ejecutar el caso de prueba, registrar resultado y guardar evidencia. Las mediciones de rendimiento, disponibilidad, restauración y hardware permanecen pendientes hasta ejecutarlas.
