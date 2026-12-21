# Trazabilidad SRS–Backend

| Requisito | Módulo backend | Evidencia esperada |
|---|---|---|
| RF-01 a RF-04 | configuration, catalog | usuarios/roles/parámetros y catálogo |
| RF-05 a RF-07 | suppliers, purchases | proveedores, compras e historial de costos |
| RF-08 a RF-11 | inventory | stock, lotes FEFO, alertas, mermas y etiquetas |
| RF-12 a RF-16 | sales | POS, ventas en espera, promociones, tickets y anulaciones |
| RF-17 a RF-20 | cash | apertura, movimientos, pagos mixtos y cierre |
| RF-21 a RF-22 | customers | identificación e historial de clientes |
| RF-23 a RF-26 | reports | inventario, ventas, cierres y clientes frecuentes |
| RNF-01 a RNF-03 | API, queries, indexes | pruebas de rendimiento y concurrencia |
| RNF-04 a RNF-10 | API contract, integrations | mensajes, operación LAN y adaptadores de periféricos |
| RNF-11 a RNF-13 | db, migrations, scripts | integridad, retención y respaldos |
| RNF-14 a RNF-16 | core/money, modular packages | precisión decimal, capas y licencias |
| RNF-17 a RNF-20 | sales, auth, audit | ACID, sesiones, auditoría y portabilidad |
| RNF-21 | docs | manuales y guía de operación |

Los requisitos se consideran implementados solo cuando existe endpoint/servicio, pruebas automatizadas y evidencia de aceptación. Esta tabla se actualizará durante la construcción.
