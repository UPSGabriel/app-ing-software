# Manual del Cajero

## Inicio del turno
1. Iniciar sesión.
2. Abrir turno con POST /api/v1/cash/shifts/open, indicando número de caja y fondo inicial.
3. Consultar el turno actual en GET /api/v1/cash/shifts/current.

## Registrar una venta
1. Buscar el producto con GET /api/v1/catalog/products/lookup usando código de barras o nombre.
2. Crear un borrador en POST /api/v1/sales.
3. Verificar cantidad, precio y total.
4. Si el cliente espera, suspender con POST /api/v1/sales/{id}/suspend.
5. Recuperar una venta en espera con POST /api/v1/sales/{id}/resume.
6. Si no se realizará el cobro, cancelar con POST /api/v1/sales/{id}/cancel antes de cerrar el turno.
7. Confirmar cobro con POST /api/v1/sales/{id}/confirm, registrando uno o varios medios de pago.
8. Consultar ticket con GET /api/v1/sales/{id}/ticket. La reimpresión debe indicar copy=true.

## Cierre
1. No deben quedar ventas en borrador ni en espera.
2. Registrar ingresos/egresos autorizados.
3. Contar efectivo por denominación y registrar totales de tarjeta y transferencia.
4. Si existe cualquier diferencia, explicar el motivo en observación.
5. Cerrar con POST /api/v1/cash/shifts/{id}/close.

## Restricciones
- No se puede vender sin turno abierto.
- No se puede cerrar caja con ventas pendientes.
- No se puede consultar ventas de otro cajero.
- No se puede anular una venta confirmada; esa acción requiere Administrador.
