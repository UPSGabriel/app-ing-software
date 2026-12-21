# Modelo de datos lógico del SGM

El esquema se implementa en PostgreSQL y se versiona con Alembic. Las claves foráneas usan restricciones que preservan la historia: no se elimina un producto, cliente o proveedor que ya tenga transacciones asociadas. Se utiliza inactivación lógica cuando corresponde.

## Diagrama entidad-relación

~~~mermaid
erDiagram
    ROLE ||--o{ USER : asigna
    USER ||--o{ USER_SESSION : autentica
    USER ||--o{ AUDIT_LOG : genera
    CATEGORY ||--o{ PRODUCT : clasifica
    SUPPLIER ||--o{ PURCHASE : abastece
    USER ||--o{ PURCHASE : registra
    PURCHASE ||--o{ PURCHASE_DETAIL : contiene
    PRODUCT ||--o{ PURCHASE_DETAIL : compra
    PRODUCT ||--o{ INVENTORY_LOT : agrupa
    PRODUCT ||--o{ INVENTORY_MOVEMENT : registra
    INVENTORY_LOT ||--o{ INVENTORY_MOVEMENT : afecta
    USER ||--o{ INVENTORY_MOVEMENT : ejecuta
    CUSTOMER ||--o{ SALE : compra
    CASH_SHIFT ||--o{ SALE : procesa
    USER ||--o{ SALE : atiende
    SALE ||--o{ SALE_DETAIL : contiene
    PRODUCT ||--o{ SALE_DETAIL : vendido
    SALE ||--o{ PAYMENT : recibe
    USER ||--o{ CASH_SHIFT : abre
    CASH_SHIFT ||--o{ CASH_MOVEMENT : registra
    USER ||--o{ CASH_MOVEMENT : ejecuta
    PROMOTION ||--o{ PROMOTION_PRODUCT : aplica
    PRODUCT ||--o{ PROMOTION_PRODUCT : participa

    ROLE {
        int id_rol PK
        string nombre UK
        json permisos_json
        bool activo
    }
    USER {
        int id_usuario PK
        int id_rol FK
        string username UK
        string password_hash
        bool activo
    }
    USER_SESSION {
        int id_sesion PK
        int id_usuario FK
        string jti UK
        datetime expira_en
        datetime revocada_en
    }
    CATEGORY {
        int id_categoria PK
        string nombre UK
        bool activo
    }
    PRODUCT {
        int id_producto PK
        int id_categoria FK
        string codigo_barras UK
        decimal precio_venta
        decimal costo_unit
        decimal stock_actual
        decimal stock_minimo
    }
    SUPPLIER {
        int id_proveedor PK
        string ruc UK
        string razon_social
    }
    PURCHASE {
        int id_compra PK
        int id_proveedor FK
        int id_usuario FK
        string numero_factura
        decimal total
        string estado
    }
    PURCHASE_DETAIL {
        int id_det_compra PK
        int id_compra FK
        int id_producto FK
        decimal cant_pedida
        decimal cant_recibida
        decimal costo_unit
    }
    INVENTORY_LOT {
        int id_lote PK
        int id_producto FK
        string numero_lote
        date fecha_caducidad
        decimal cant_actual
    }
    INVENTORY_MOVEMENT {
        int id_mov_inv PK
        int id_producto FK
        int id_lote FK
        int id_usuario FK
        string tipo_mov
        decimal cantidad
    }
    CUSTOMER {
        int id_cliente PK
        string identificacion UK
        string nombres_razon_social
    }
    PROMOTION {
        int id_promocion PK
        string nombre
        string tipo
        date fecha_inicio
        date fecha_fin
    }
    PROMOTION_PRODUCT {
        int id_promocion PK, FK
        int id_producto PK, FK
        decimal cant_minima
    }
    CASH_SHIFT {
        int id_turno PK
        int id_usuario FK
        int numero_caja
        decimal fondo_inicial
        decimal efectivo_esperado
        string estado
    }
    SALE {
        int id_venta PK
        int id_turno FK
        int id_usuario FK
        int id_cliente FK
        string num_secuencial UK
        decimal total_pagar
        string estado
    }
    SALE_DETAIL {
        int id_det_venta PK
        int id_venta FK
        int id_producto FK
        decimal cantidad
        decimal precio_unit
        decimal costo_unit_snapshot
    }
    PAYMENT {
        int id_pago PK
        int id_venta FK
        string medio_pago
        decimal monto
        decimal vuelto
    }
    CASH_MOVEMENT {
        int id_mov_caja PK
        int id_turno FK
        int id_usuario FK
        string tipo_mov
        decimal monto
    }
    AUDIT_LOG {
        int id_auditoria PK
        int id_usuario FK
        string entidad
        string accion
        json valor_anterior
        json valor_nuevo
    }
    GENERAL_PARAMETER {
        int id_parametro PK
        decimal tasa_iva
        decimal max_desc_cajero
        int dias_alerta_caducidad
    }
~~~

## Criterios de integridad

- Las relaciones de compra, venta, caja, inventario y usuarios se representan con claves foráneas.
- Los códigos de barras, identificaciones, usuarios y números secuenciales tienen restricciones de unicidad.
- La cantidad de inventario no puede ser negativa.
- Los importes se almacenan en NUMERIC y se procesan con Decimal.
- Las ventas confirmadas, anuladas y canceladas conservan sus datos; los detalles no se eliminan.
- Auditoría, pagos y movimientos de caja/inventario son de solo inserción.
- Un turno de caja cerrado no se modifica.
- Una sesión JWT se puede revocar individualmente mediante USER_SESSION.

## Extensiones respecto del modelo conceptual

USER_SESSION implementa revocación y expiración de tokens. PROMOTION_PRODUCT representa la relación muchos-a-muchos entre promociones y productos. costo_unit_snapshot guarda el costo del producto al momento del cobro para que el margen histórico no cambie cuando varíe el costo de compra. GENERAL_PARAMETER conserva valores que el Administrador puede modificar sin recompilar el backend.
