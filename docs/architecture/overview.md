# Arquitectura del SGM v1.0

## Contexto de despliegue

El SGM se ejecuta en un único local comercial. PostgreSQL y FastAPI se alojan en el equipo servidor del minimercado. Los puestos de caja y administración consumen la API por la red LAN. No se implementa una arquitectura de microservicios: para el tamaño y alcance del sistema se utiliza un backend modular único, más sencillo de desplegar, respaldar y mantener.

## Tecnologías

- FastAPI: API REST y contrato OpenAPI.
- PostgreSQL 16: persistencia transaccional.
- SQLAlchemy 2: ORM y consultas.
- Alembic: versionamiento del esquema.
- Pydantic: validación de entradas y respuestas.
- JWT y Argon2: autenticación y protección de credenciales.
- Docker Compose: ejecución reproducible.
- Pytest y Ruff: pruebas y análisis estático.

## Capas

~~~text
Puesto POS / Administración / Bodega
                |
             HTTP(S)
                |
       Router / Controller
       - rutas y códigos HTTP
       - validación del contrato
                |
             Service
       - reglas de negocio
       - autorización funcional
       - coordinación transaccional
                |
            Repository
       - consultas SQLAlchemy
       - lectura y persistencia
                |
             Model
       - entidades y restricciones
                |
           PostgreSQL
~~~

Cada módulo contiene sus propios modelos, esquemas, repositorios, servicios y routers. Las dependencias se dirigen hacia las capas internas; los modelos no conocen HTTP ni las interfaces de usuario.

## Módulos

| Módulo | Responsabilidad |
|---|---|
| configuration | usuarios, roles, sesiones, parámetros y auditoría |
| catalog | categorías y productos |
| suppliers | proveedores, compras y recepción |
| inventory | lotes, movimientos, alertas, ajustes y etiquetas |
| sales | POS, promociones, pagos, comprobantes y anulaciones |
| cash | turnos, movimientos, arqueo y cierre |
| customers | identificación, historial y preferencias |
| reports | consultas operativas y exportación |
| integrations | puente desacoplado para impresora ESC/POS |

## Transacción de venta

~~~mermaid
sequenceDiagram
    participant POS as Puesto POS
    participant API as FastAPI
    participant S as SalesService
    participant DB as PostgreSQL

    POS->>API: Crear borrador
    API->>S: Validar turno, cliente y productos
    S->>DB: Consultar y bloquear productos
    S->>DB: Guardar borrador y detalle
    DB-->>S: Borrador creado
    S-->>POS: Total calculado
    POS->>API: Confirmar pago
    API->>S: Confirmar venta
    S->>DB: Bloquear venta, turno, productos y lotes
    S->>DB: Validar stock y pagos
    S->>DB: Descontar lotes FEFO
    S->>DB: Registrar pagos, caja, ticket y auditoría
    S->>DB: COMMIT
    DB-->>S: Confirmación
    S-->>POS: Ticket secuencial
~~~

La confirmación utiliza una sola transacción ACID. Si una validación falla, la transacción se revierte. Las filas de productos, lotes, venta y turno se bloquean con SELECT FOR UPDATE para reducir el riesgo de sobreventa por operaciones simultáneas.

## Reglas de integridad

- Los importes se calculan con Decimal y se almacenan con NUMERIC.
- Las cantidades admiten tres decimales; los costos unitarios cuatro; los importes monetarios dos.
- El inventario se descuenta por lotes siguiendo FEFO (primero caduca, primero sale).
- No se permite stock negativo.
- Los movimientos, pagos y registros de auditoría son de solo inserción.
- Un turno cerrado queda protegido contra modificaciones posteriores.
- Una venta confirmada solo puede pasar a anulada conservando sus datos originales.
- Los cambios relevantes registran usuario, fecha, acción y motivo cuando aplica.

## Periféricos

El lector de código de barras USB se utiliza como dispositivo HID de teclado. La impresora térmica y el cajón monedero se integran mediante un agente local ESC/POS configurable. FastAPI no intenta acceder directamente a un puerto USB remoto; envía trabajos al agente local y reporta error si este no está disponible.

## Decisiones y límites

La solución es un monolito modular desplegado en LAN, no un sistema multi-sucursal ni una plataforma de comercio electrónico. El puente físico ESC/POS requiere desarrollar/instalar el agente compatible con el modelo de impresora y probarlo en el equipo del minimercado.
