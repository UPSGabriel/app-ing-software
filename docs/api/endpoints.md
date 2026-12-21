# Catálogo inicial de endpoints

Prefijo de API: /api/v1. La especificación completa y los esquemas se publican en Swagger: /docs.

| Método | Ruta | Uso | Permiso principal |
|---|---|---|---|
| POST | /auth/login | Iniciar sesión | Público |
| POST | /auth/logout | Cerrar sesión | Token |
| GET | /auth/me | Usuario actual | Token |
| GET/POST/PATCH | /users | Usuarios | users:read / users:write |
| GET | /roles | Roles disponibles | users:read |
| GET | /audit | Consultar auditoría con filtros por entidad, acción, usuario y fechas | audit:read |
| GET/PUT | /parameters | Parámetros del local | settings:read / settings:write |
| GET/POST/PATCH | /catalog/categories | Categorías | catalog:read / catalog:write |
| GET/POST/PATCH | /catalog/products | Productos | catalog:read / catalog:write |
| GET | /catalog/products/lookup | Buscar por código o nombre | catalog:read |
| GET/POST/PATCH | /suppliers | Proveedores | suppliers:read / suppliers:write |
| GET/POST | /purchases | Historial y creación de compras | purchases:read / purchases:write |
| GET | /purchases/{id} | Detalle de compra | purchases:read |
| POST | /purchases/{id}/cancel | Anular pedido pendiente o recepción parcial | purchases:write |
| POST | /purchases/{id}/receive | Recepción parcial/completa | purchases:write |
| POST | /purchases/{id}/cancel | Anular pedido pendiente o recepción parcial | purchases:write |
| GET | /inventory/alerts | Alertas de stock y caducidad | inventory:read |
| GET | /inventory/movements | Movimientos de inventario | inventory:read |
| POST | /inventory/adjustments | Ajuste o merma | Administrador |
| GET | /inventory/products/{id}/label | Datos de etiqueta | inventory:read |
| POST | /inventory/products/{id}/label/print | Imprimir etiqueta individual | inventory:write |
| POST | /inventory/labels/batch | Vista previa de etiquetas por productos, categoría o compra recibida | inventory:read |
| POST | /inventory/labels/batch/print | Enviar lote de etiquetas al agente ESC/POS | inventory:write |
| GET/POST | /cash/shifts | Turnos de caja | cash:read / cash:write |
| POST | /cash/shifts/open | Abrir turno | cash:write |
| GET | /cash/shifts/current | Consultar turno abierto del usuario | cash:read |
| POST | /cash/shifts/{id}/close | Arqueo y cierre | cash:write |
| POST | /cash/shifts/{id}/movements | Ingreso/egreso | cash:write |
| GET/POST | /sales | Consultar y crear borradores POS | sales:read / sales:write |
| GET | /sales/{id} | Consultar venta | sales:read |
| GET/POST | /sales/promotions | Consultar y crear promociones | sales:read / sales:write |
| POST | /sales/{id}/suspend | Suspender venta | sales:write |
| POST | /sales/{id}/resume | Recuperar venta | sales:write |
| POST | /sales/{id}/cancel | Cancelar borrador o venta en espera | sales:write |
| POST | /sales/{id}/confirm | Confirmar cobro | sales:write |
| POST | /sales/{id}/void | Anular comprobante | Administrador |
| GET | /sales/{id}/ticket | Consultar/reimprimir ticket | sales:read |
| POST | /sales/{id}/ticket/print | Enviar ticket a agente local | sales:write |
| GET/POST/PATCH | /customers | Clientes | customers:read / customers:write |
| GET | /customers/{id}/history | Historial y preferencias | customers:read |
| GET | /reports/inventory | Reporte inventario | reports:read |
| GET | /reports/sales | Reporte de ventas; orden por unidades o ingresos | reports:read |
| GET | /reports/cash-shifts/{id} | Reporte de caja | reports:read |
| GET | /reports/frequent-customers | Clientes frecuentes | reports:read |

Las rutas exactas y los códigos de respuesta deben verificarse en el OpenAPI generado por la versión que se ejecute.
