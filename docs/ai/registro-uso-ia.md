# Anexo: registro de uso de herramientas de IA

Este anexo registra las interacciones principales de IA que apoyaron la planificación y construcción del backend. Los prompts se reproducen de la conversación del estudiante; las respuestas se resumen cuando son extensas. El grupo debe añadir cualquier uso adicional que realice durante la validación.

## Interacción 1 - Preparación del repositorio personal

**Herramienta:** ChatGPT (GPT-6).

**Prompt utilizado:**

> hola broo, ahora si vamos a hacer la parte de la app, como ya tienes el contexto de todo pues lo haremos contigo aqui de una, te paso el repo, de mi cuenta, personal, no la de weconnect, para que hagas todo alli porfavor bro

**Respuesta obtenida (síntesis):**

Se revisó la autorización de GitHub, se identificó la cuenta personal UPSGabriel, se mantuvo el repositorio privado y se preparó el trabajo en una rama independiente con Pull Request en borrador para no modificar main.

**Revisión crítica (menos de 100 palabras):**

La conexión se verificó con la cuenta personal correcta y no se compartieron contraseñas ni tokens en el chat. El repositorio se mantuvo privado. Los cambios se publicaron en una rama y se dejaron para revisión; no se integraron a main automáticamente. El grupo debe revisar los permisos y confirmar que todos los integrantes puedan acceder antes de distribuir tareas.

## Interacción 2 - Selección de arquitectura y construcción del backend

**Herramienta:** ChatGPT (GPT-6).

**Prompt utilizado:**

> nada ha dedcidido el grupo bro, decide la mejor arqutecutra tu, y tambien de acuerdo a lo que aportamos en el foro, haz la mejor implementacion con todo lo que pide el profe

**Respuesta obtenida (síntesis):**

Se seleccionó FastAPI, PostgreSQL, SQLAlchemy 2, Alembic, Pydantic, JWT, Argon2, Pytest y Swagger. Se construyeron módulos de configuración, catálogo, proveedores/compras, inventario, ventas, caja, clientes y reportes, aplicando separación Model, Repository, Service y Router.

**Fragmento de código generado con apoyo de IA:**

El siguiente fragmento pertenece a SalesService y muestra la aplicación de FEFO y el registro del movimiento de inventario al confirmar una venta:

~~~python
lots = list(self.db.scalars(
    select(InventoryLot)
    .where(
        InventoryLot.id_producto == product.id_producto,
        InventoryLot.cant_actual > 0,
    )
    .order_by(
        InventoryLot.fecha_caducidad.asc().nulls_last(),
        InventoryLot.id_lote.asc(),
    )
    .with_for_update()
))
for lot in lots:
    if remaining <= 0:
        break
    taken = min(lot.cant_actual, remaining)
    lot.cant_actual = quantity(lot.cant_actual - taken)
    running_stock = quantity(running_stock - taken)
    remaining = quantity(remaining - taken)
    self.db.add(InventoryMovement(
        id_producto=product.id_producto,
        id_lote=lot.id_lote,
        id_usuario=user_id,
        tipo_mov="SALIDA_VENTA",
        cantidad=taken,
        stock_anterior=before,
        stock_nuevo=running_stock,
        motivo=f"VENTA:{sale.id_venta}",
    ))
~~~

**Revisión crítica del fragmento (menos de 100 palabras):**

El fragmento pertenece a la capa Service y no mezcla reglas de negocio con HTTP. Bloquea los lotes, consume primero el que caduca antes, reduce existencias y registra cada movimiento dentro de la transacción de confirmación. Se revisó el orden de bloqueo de productos y lotes para reducir interbloqueos. Aún debe probarse con PostgreSQL y ventas concurrentes; no se considera validado hasta ejecutar las pruebas y revisar el resultado con el grupo.

## Interacción 3 - Automatización de instalación y ejecución

**Herramienta:** ChatGPT (GPT-6).

**Prompt utilizado:**

> bro, dime que necesitas que haga pero la cosa es que tu me des haciendo todooo, yo luego oslo ejecuto y veo que todo funcione nada más

**Respuesta obtenida (síntesis):**

Se prepararon scripts PowerShell para iniciar, detener, revisar registros, ejecutar pruebas, generar respaldos y restaurar PostgreSQL. Docker Compose levanta la base de datos y la API; el primer inicio genera secretos locales aleatorios y solicita crear el Administrador.

**Revisión crítica (menos de 100 palabras):**

La automatización reduce pasos manuales y evita instalar dependencias de Python en Windows. Los secretos se generan localmente y no se guardan en el repositorio. Sin embargo, los scripts todavía deben ejecutarse en el equipo del estudiante; se debe comprobar el arranque, ejecutar Pytest/Ruff y realizar una restauración cronometrada. No se afirma que el sistema funciona hasta tener esas evidencias.

## Interacción 4 - Auditoría de CI y cierre de requisitos

**Herramienta:** ChatGPT (GPT-6).

**Prompt utilizado:**

> brooo, termina todo por favor, solo quiero llegar para hacer las pruebas y enviar el programa al AVAC, asi que porfa ayudame bien bro, tqm

**Respuesta obtenida (síntesis):**

Se revisaron los registros de GitHub Actions y se corrigieron problemas de migraciones Alembic, inicialización de variables en recepción, dependencias de FastAPI y anotaciones de tipos en repositorios. Se completaron filtros y anulación de compras, dirección de clientes, etiquetas por lote, ordenamiento de reportes y consulta administrativa filtrable de auditoría. Se añadieron pruebas automatizadas de autenticación, recepción, FEFO, caja, rollback, auditoría y exportación.

**Revisión crítica (menos de 100 palabras):**

Las correcciones se contrastaron con los registros reales de CI y los requisitos RF-06, RF-07, RF-11, RF-21, RF-24 y RNF-19. Se conservaron transacciones y auditoría; las migraciones verifican columnas y restricciones antes de crearlas. La CI final aprobó migraciones PostgreSQL 16, Ruff, 23 pruebas y construcción/arranque del contenedor Docker. Las pruebas de servicios usan SQLite aislada y la auditoría append-only se verifica en PostgreSQL. Siguen pendientes la aceptación del grupo, rendimiento, concurrencia de varias cajas, restauración cronometrada y periféricos físicos.

## Registro de revisión y responsabilidad

- La IA generó propuestas, código y documentación; no sustituye la revisión del grupo.
- El grupo debe verificar que la implementación corresponda a la SRS y SDD.
- Los resultados de pruebas deben ser reales y no generados por IA.
- No atribuir a un integrante commits que no realizó.
- Añadir al anexo nuevas interacciones de IA que aporten código, análisis o documentación a la entrega.
