# ADR-001: Selección del stack del backend

- Estado: Aceptada
- Fecha: 2026-12-20
- Contexto: T02.03 permite Spring Boot, FastAPI, Flask o Django REST Framework. La SDD define cliente-servidor en LAN, tres capas modulares, PostgreSQL, transacciones ACID, aritmética decimal exacta y RBAC.

## Decisión

Usar FastAPI con Python 3.11+, PostgreSQL, SQLAlchemy 2, Alembic, Pydantic, PyJWT, pwdlib/Argon2 y Pytest.

## Motivos

1. FastAPI publica OpenAPI y Swagger UI automáticamente.
2. Pydantic valida contratos HTTP sin mezclar reglas de negocio en controladores.
3. SQLAlchemy permite modelar relaciones y transacciones explícitas en PostgreSQL.
4. El ecosistema Python facilita pruebas y desarrollo local con PyCharm.
5. Los componentes son de código abierto y adecuados para un minimercado de un solo local.

## Consecuencias y controles

- Mantener Model, Repository, Service y Router separados.
- Usar `Decimal`/`NUMERIC`, nunca `float`, para dinero, IVA y costos.
- Las operaciones críticas de venta deben ejecutarse en una transacción ACID, bloqueando filas de inventario cuando corresponda.
- Aplicar RBAC en servidor, no solo en la interfaz.
- Desplegar API y PostgreSQL en el servidor local; clientes por HTTP/HTTPS dentro de LAN.
- No considerar terminado un módulo hasta tener migraciones, pruebas, manejo de errores y trazabilidad con RF/RNF.

## Alternativas

Spring Boot también sería válido y tiene un ecosistema empresarial sólido. Se elige FastAPI por menor fricción inicial y documentación automática, sin sacrificar separación arquitectónica.
