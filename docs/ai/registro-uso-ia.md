# Registro de uso de herramientas de IA

Este registro documenta la asistencia utilizada para apoyar decisiones y desarrollo. El grupo debe mantenerlo actualizado con las interacciones relevantes y revisar cada cambio antes de presentarlo como trabajo propio.

## Interacción 1 - Selección de arquitectura e implementación inicial

**Herramienta:** ChatGPT (GPT-6).

**Prompt enviado por el estudiante:**

> nada ha dedcidido el grupo bro, decide la mejor arqutecutra tu, y tambien de acuerdo a lo que aportamos en el foro, haz la mejor implementacion con todo lo que pide el profe

**Respuesta obtenida (síntesis):**

Se recomendó FastAPI con PostgreSQL, SQLAlchemy 2, Alembic, Pydantic, JWT, Argon2, Pytest y Swagger. Se propuso separar Model, Repository, Service y Router/Controller, utilizar Decimal/NUMERIC para dinero y transacciones ACID para ventas e inventario.

**Revisión crítica del estudiante (menos de 100 palabras):**

La propuesta se contrastó con el alcance del SGM y la arquitectura por capas. Se revisaron permisos, control de concurrencia, lotes FEFO, caja, anulaciones, reportes y auditoría. Se identificó que la impresión física necesita un agente ESC/POS compatible y que la disponibilidad y recuperación deben demostrarse con pruebas reales. El código generado no se considera correcto por defecto: debe ejecutarse, probarse, revisarse con el grupo y corregirse antes de integrarlo a la rama principal.

## Registro de revisión técnica

- Se separaron reglas de negocio de routers y repositorios.
- Se añadieron pruebas automatizadas y una canalización CI; su resultado debe verificarse en GitHub Actions.
- Se incorporaron triggers PostgreSQL para proteger auditoría y movimientos críticos.
- Se documentaron limitaciones pendientes: periféricos físicos, medición de rendimiento, restauración cronometrada y revisión del grupo.

## Actualización obligatoria

Por cada nueva interacción de IA que aporte código, diseño, documentación o análisis a la entrega, agregar:
1. Herramienta utilizada.
2. Prompt real enviado.
3. Respuesta relevante obtenida (sin copiar contenido innecesario).
4. Revisión crítica de máximo 100 palabras.
5. Cambios aceptados, modificados o descartados por el grupo.

No atribuir a los estudiantes la autoría de código generado automáticamente sin revisión y comprensión.
