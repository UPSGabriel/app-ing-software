# Manual del Bodeguero

## Catálogo
1. Consultar categorías en GET /api/v1/catalog/categories.
2. Registrar categorías y productos.
3. Utilizar un código de barras único.
4. Definir unidad como unidad, kg o litro. Los productos por unidad solo admiten cantidades enteras; peso y volumen admiten fracciones.

## Proveedores y compras
1. Registrar proveedor con RUC válido.
2. Crear una compra con proveedor, factura y detalle.
3. Consultar el historial por proveedor, fecha o producto.
4. Registrar la recepción parcial o completa.
5. Para productos perecibles, indicar fecha de caducidad y número de lote.
6. No se puede recibir un lote vencido.

## Inventario
- Consultar stock, alertas de stock mínimo y lotes próximos a caducar.
- Consultar movimientos por producto.
- Los ajustes y mermas requieren autorización de Administrador y motivo.
- Las salidas de inventario se aplican por FEFO: primero se utiliza el lote con fecha de caducidad más próxima.

## Etiquetas
Consultar los datos de etiqueta y solicitar impresión mediante el endpoint de inventario. La impresión física requiere que el agente local ESC/POS esté instalado y configurado. Si el agente no responde, la API informa que no pudo enviar el trabajo; no debe asumirse que la etiqueta se imprimió.
