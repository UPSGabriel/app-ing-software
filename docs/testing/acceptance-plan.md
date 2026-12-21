# Plan de pruebas y aceptación del SGM

## Cómo ejecutar

Con Docker Desktop abierto:

~~~powershell
.\scripts\start.ps1
.\scripts\test.ps1
~~~

CI ejecuta migraciones sobre PostgreSQL 16, Ruff y Pytest. Las pruebas de flujos de negocio usan una base SQLite en memoria aislada; la prueba de inmutabilidad de auditoría se ejecuta contra PostgreSQL. La aceptación funcional debe realizarse con datos de prueba y cuentas separadas por rol.

## Casos de prueba funcionales

| ID | Escenario | Resultado esperado |
|---|---|---|
| T-01 | Login correcto | JWT válido y rol devuelto |
| T-02 | Cinco contraseñas incorrectas | Cuenta bloqueada durante 10 minutos |
| T-03 | Usuario sin permiso intenta registrar compra | HTTP 403 |
| T-04 | Crear producto con código repetido | Operación rechazada |
| T-05 | Inactivar categoría con productos activos | Operación rechazada |
| T-06 | Crear compra y recibir una parte | Stock aumenta solo por lo recibido; estado parcial |
| T-07 | Recibir el saldo pendiente | Compra pasa a completada |
| T-08 | Producto perecible sin caducidad | Recepción rechazada |
| T-09 | Ajuste de salida mayor al stock | Operación rechazada y stock intacto |
| T-10 | Buscar producto por código | Devuelve el producto correcto |
| T-11 | Crear venta sin turno abierto | Operación rechazada |
| T-12 | Suspender y recuperar una venta | Borrador se conserva y no altera stock |
| T-13 | Confirmar venta con pago mixto | Pago, ticket, caja y stock se guardan juntos |
| T-14 | Confirmar dos ventas concurrentes por la última unidad | Solo una puede consumir la unidad |
| T-15 | Falla durante la confirmación | Rollback completo, sin pago ni movimiento parcial |
| T-16 | Anular venta confirmada | Ticket queda anulado y stock se restituye |
| T-17 | Modificar auditoría por SQL | Trigger rechaza UPDATE/DELETE |
| T-18 | Modificar turno cerrado | Trigger rechaza modificación |
| T-19 | Cerrar caja con diferencia sin observación | Operación rechazada |
| T-20 | Exportar reporte a CSV/XLSX/PDF | Archivo abre y conserva columnas y valores |
| T-21 | Imprimir ticket/etiqueta con agente disponible | Agente confirma recepción del trabajo |
| T-22 | Imprimir sin agente configurado | API devuelve 503 sin afirmar impresión exitosa |
| T-23 | Cajero consulta venta o turno de otro cajero | API responde 404 o no incluye registros ajenos |
| T-24 | Registrar cantidad fraccionaria para producto por unidad | Operación rechazada; kg y litro sí aceptan fracciones |
| T-25 | Recibir dos veces el mismo lote con fecha/ubicación distinta | Operación rechazada y stock sin cambios |
| T-26 | Cerrar caja con ventas en borrador o espera | Cierre rechazado hasta cobrar o cancelar esas ventas |
| T-27 | Suspender, recuperar o cancelar venta tras cierre del turno | Operación rechazada |
| T-28 | Anular una compra con recepción parcial | Pedido anulado, unidades recibidas permanecen en stock y se conserva auditoría |
| T-29 | Generar etiquetas por productos, categoría o compra recibida | Vista previa devuelve solo productos activos y realmente recibidos, con copias por artículo |
| T-30 | Vender productos con varios lotes | Se consume primero el lote con caducidad más próxima (FEFO) |
| T-31 | Registrar dos veces la misma factura del mismo proveedor | Segunda compra rechazada por validación y restricción única |

## Cobertura automatizada actual

- Autenticación: bloqueo de cuenta tras cinco intentos fallidos.
- Compras: recepción parcial, actualización de costo, anulación controlada, filtro por estado/documento y prevención de factura duplicada.
- Inventario: generación de etiquetas por selección de productos y categoría, además de compra recibida.
- POS: suspensión/recuperación, consumo FEFO, actualización de efectivo y rollback cuando el stock no está disponible.
- Exportaciones: CSV UTF-8, XLSX, PDF y escape de caracteres especiales.
- PostgreSQL: migraciones y protección append-only de auditoría; API de consulta filtra por entidad, acción, usuario y fechas y devuelve valores JSON decodificados.
- Cantidades: enteros para unidad y fracciones para kg/litro.

Los escenarios restantes de la tabla siguen pendientes de ejecución manual o de ampliar las pruebas automatizadas. El resultado verde de CI no sustituye la aceptación con el grupo.

## Pruebas no funcionales

1. **Concurrencia:** ejecutar ventas paralelas sobre el mismo producto y comprobar que el stock nunca sea negativo.
2. **Rendimiento:** medir tiempo de respuesta con volúmenes representativos del minimercado; registrar hardware, cantidad de datos y percentiles.
3. **Recuperación:** crear respaldo, restaurar en base limpia y medir el tiempo total. El objetivo indicado en la SRS debe demostrarse con cronómetro.
4. **Retención:** verificar política de conservación de respaldos y acceso restringido.
5. **Seguridad:** probar permisos por rol, bloqueo de cuenta, cierre de sesión, expiración y acceso a rutas protegidas.
6. **Periféricos:** probar el lector USB, impresora térmica y cajón monedero en el equipo físico previsto.

## Evidencias que debe conservar el grupo

- Captura de Swagger con rutas por módulo.
- Capturas de resultados de pruebas automatizadas.
- Prueba de una compra con recepción parcial y completa.
- Prueba de venta y comprobante.
- Prueba de arqueo y cierre.
- Evidencia de exportación de reportes.
- Evidencia de respaldo y restauración cronometrada.
- Evidencia de impresión física, solo después de instalar el agente compatible.

No se debe marcar un caso como aprobado si no se ejecutó y guardó evidencia.
