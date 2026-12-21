# Modelo de datos lógico del SGM

El esquema se implementa en PostgreSQL y se versiona con Alembic. Las claves foráneas usan restricciones que preservan la historia: no se elimina un producto, cliente o proveedor que ya tenga transacciones asociadas. Se utiliza inactivación lógica cuando corresponde.

## Diagrama entidad-relación

~~~mermaid
erDiagram
    ROL ||--o{ USUARIO : asigna
    USUARIO ||--o{ SESION_USUARIO : autentica
    USUARIO ||--o{ AUDITORIA : genera
    CATEGORIA ||--o{ PRODUCTO : clasifica
    PROVEEDOR ||--o{ COMPRA : abastece
    USUARIO ||--o{ COMPRA : registra
    COMPRA ||--o{ DETALLE_COMPRA : contiene
    PRODUCTO ||--o{ DETALLE_COMPRA : compra
    PRODUCTO ||--o{ LOTE_INVENTARIO : agrupa
    PRODUCTO ||--o{ MOVIMIENTO_INVENTARIO : registra
    LOTE_INVENTARIO ||--o{ MOVIMIENTO_INVENTARIO : afecta
    USUARIO ||--o{ MOVIMIENTO_INVENTARIO : ejecuta
    CLIENTE ||--o{ VENTA : compra
    CAJA_TURNO ||--o{ VENTA : procesa
    USUARIO ||--o{ VENTA : atiende
    VENTA ||--o{ DETALLE_VENTA : contiene
    PRODUCTO ||--o{ DETALLE_VENTA : vendido
    VENTA ||--o{ PAGO : recibe
    USUARIO ||--o{ CAJA_TURNO : abre
    CAJA_TURNO ||--o{ MOVIMIENTO_CAJA : registra
    USUARIO ||--o{ MOVIMIENTO_CAJA : ejecuta
    PROMOCION ||--o{ PROMOCION_PRODUCTO : aplica
    PRODUCTO ||--o{ PROMOCION_PRODUCTO : participa

    ROL {
        int id_rol PK
        string nombre UK
        json permisos_json
        bool activo
    }
    USUARIO {
        int id_usuario PK
        int id_rol FK
        string username UK
        string password_hash
        bool activo
    }
    SESION_USUARIO {
        int id_sesion PK
        int id_usuario FK
        string jti UK
        datetime expira_en
        datetime revocada_en
    }
    CATEGORIA {
        int id_categoria PK
        string nombre UK
        bool activo
    }
    PRODUCTO {
        int id_producto PK
        int id_categoria FK
        string codigo_barras UK
        decimal precio_venta
        decimal costo_unit
        decimal stock_actual
        decimal stock_minimo
    }
    PROVEEDOR {
        int id_proveedor PK
        string ruc UK
        string razon_social
    }
    COMPRA {
        int id_compra PK
        int id_proveedor FK
        int id_usuario FK
        string numero_factura
        decimal total
        string estado
    }
    DETALLE_COMPRA {
        int id_det_compra PK
        int id_compra FK
        int id_producto FK
        decimal cant_pedida
        decimal cant_recibida
        decimal costo_unit
    }
    LOTE_INVENTARIO {
        int id_lote PK
        int id_producto FK
        string numero_lote
        date fecha_caducidad
        decimal cant_actual
    }
    MOVIMIENTO_INVENTARIO {
        int id_mov_inv PK
        int id_producto FK
        int id_lote FK
        int id_usuario FK
        string tipo_mov
        decimal cantidad
    }
    CLIENTE {
        int id_cliente PK
        string tipo_doc
        string identificacion UK
        string nombres_razon_social
        string telefono
        string direccion
        string correo
    }
    PROMOCION {
        int id_promocion PK
        string nombre
        string tipo
        date fecha_inicio
        date fecha_fin
    }
    PROMOCION_PRODUCTO {
        int id_promocion PK, FK
        int id_producto PK, FK
        decimal cant_minima
    }
    CAJA_TURNO {
        int id_turno PK
        int id_usuario FK
        int numero_caja
        decimal fondo_inicial
        decimal efectivo_esperado
        string estado
    }
    VENTA {
        int id_venta PK
        int id_turno FK
        int id_usuario FK
        int id_cliente FK
        string num_secuencial UK
        decimal total_pagar
        string estado
    }
    DETALLE_VENTA {
        int id_det_venta PK
        int id_venta FK
        int id_producto FK
        decimal cantidad
        decimal precio_unit
        decimal costo_unit_snapshot
    }
    PAGO {
        int id_pago PK
        int id_venta FK
        string medio_pago
        decimal monto
        decimal vuelto
    }
    MOVIMIENTO_CAJA {
        int id_mov_caja PK
        int id_turno FK
        int id_usuario FK
        string tipo_mov
        decimal monto
    }
    AUDITORIA {
        int id_auditoria PK
        int id_usuario FK
        string entidad
        string accion
        text valor_anterior_json
        text valor_nuevo_json
    }
    PARAMETRO_GENERAL {
        int id_parametro PK
        decimal tasa_iva
        decimal max_desc_cajero
        int dias_alerta_caducidad
    }
~~~

## Criterios de integridad

- La tabla COMPRA tiene una restricción única compuesta sobre (id_proveedor, numero_factura), para evitar registrar dos veces la misma factura de un proveedor.
- Las relaciones de compra, venta, caja, inventario y usuarios se representan con claves foráneas.
- Los códigos de barras, identificaciones, usuarios y números secuenciales tienen restricciones de unicidad.
- La cantidad de inventario no puede ser negativa.
- Los importes se almacenan en NUMERIC y se procesan con Decimal.
- Las ventas confirmadas, anuladas y canceladas conservan sus datos; los detalles no se eliminan.
- Auditoría, pagos y movimientos de caja/inventario son de solo inserción.
- Un turno de caja cerrado no se modifica.
- Una sesión JWT se puede revocar individualmente mediante SESION_USUARIO.

## Extensiones respecto del modelo conceptual

SESION_USUARIO implementa revocación y expiración de tokens. PROMOCION_PRODUCTO representa la relación muchos-a-muchos entre promociones y productos. costo_unit_snapshot guarda el costo del producto al momento del cobro para que el margen histórico no cambie cuando varíe el costo de compra. PARAMETRO_GENERAL conserva valores que el Administrador puede modificar sin recompilar el backend.
