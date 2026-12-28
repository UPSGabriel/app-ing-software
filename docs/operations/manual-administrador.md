# Manual del Administrador

## Acceso
Inicie sesión mediante POST /api/v1/auth/login. Use el token JWT en Swagger con Authorize. El rol Administrador puede configurar el local, gestionar usuarios y revisar reportes.

## Configuración del minimercado
1. Consultar GET /api/v1/parameters.
2. Actualizar nombre comercial, RUC, dirección, teléfono, tasa IVA, límite de descuento, días de alerta de caducidad y pie de ticket mediante PUT /api/v1/parameters.
3. Verificar que el IVA y los límites configurados sean los aprobados por el negocio.

## Usuarios y roles
1. Crear cuentas para Cajero, Bodeguero y Contador en POST /api/v1/users.
2. Asignar un rol por persona.
3. Desactivar cuentas que ya no deban ingresar.
4. No compartir credenciales ni utilizar la cuenta Administrador para vender.

## Autorizaciones
- Autorizar descuentos manuales superiores al máximo configurado.
- Ejecutar anulaciones de comprobantes con motivo. Si el turno original ya cerró otro día, revisar el indicador de reembolso pendiente y registrar el egreso en la caja actual.
- Realizar ajustes y mermas de inventario con motivo.
- Consultar GET /api/v1/audit para revisar el historial inmutable. Puede filtrar por entidad, acción, usuario y rango de fechas; cada fila muestra quién ejecutó la operación, los valores anteriores/nuevos y el motivo.

## Reportes y respaldo
- Consultar reportes de inventario, ventas, caja y clientes frecuentes.
- Generar respaldo con scripts/backup_db.ps1.
- Verificar que el archivo de respaldo esté en la ubicación configurada en BACKUP_DIR.
- Probar restauración en un entorno controlado; no reemplazar la base de producción sin autorización.

## Evidencias de capacitación
Agregar capturas de Swagger y de la interfaz definitiva cuando se integre el frontend. Los nombres de botones pueden cambiar con la interfaz final.
