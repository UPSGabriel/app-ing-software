# T02.04 — Pruebas unitarias y cobertura de código

## Objetivo

Verificar mediante pruebas automatizadas la lógica del backend del Sistema de Gestión de Minimercado y mantener una cobertura mínima global del 60% sobre el paquete `app`.

## Herramientas

- Python 3.13.
- Pytest para organizar y ejecutar los casos.
- pytest-cov como integración de Pytest con Coverage.py.
- Coverage.py para medir y generar los reportes de cobertura.
- Ruff para revisar errores estáticos.

## Configuración de cobertura

La configuración se encuentra en `pyproject.toml`:

- El paquete medido es `app`.
- El reporte de consola muestra las líneas no cubiertas.
- El umbral mínimo obligatorio es 60%.
- Una ejecución por debajo del umbral devuelve un código de error y hace fallar la validación.
- Se generan reportes HTML y XML en CI.
- El script de PowerShell copia los reportes HTML y XML desde el contenedor a `reports/coverage/`.

La cobertura informada es cobertura de sentencias/líneas ejecutables. No se declara cobertura de ramas porque no se configuró esa métrica.

## Organización de las pruebas

| Archivo | Enfoque |
|---|---|
| `test_api.py` | Respuestas públicas y publicación de rutas OpenAPI |
| `test_business_flows.py` | Compras, recepción parcial, inventario, ventas, FEFO, caja, rollback y auditoría |
| `test_core_validators.py` | Cédula y RUC ecuatorianos: tipos válidos y entradas inválidas |
| `test_dependencies.py` | Sesiones, expiración, inactividad administrativa, roles y permisos |
| `test_domain.py` | Redondeo decimal, validación documental y esquema |
| `test_exports.py` | Exportaciones CSV, XLSX y PDF |
| `test_health.py` | Disponibilidad de la API |
| `test_immutable_audit.py` | Protección de auditoría append-only en PostgreSQL |
| `test_security.py` | Hash de contraseñas y claims del token JWT |
| `test_unit_quantities.py` | Cantidades enteras para unidad y fraccionarias para kg/litro |

Las pruebas comprueban resultados, errores esperados, cambios persistidos y efectos secundarios relevantes. No se considera suficiente ejecutar un método sin verificar su comportamiento.

## Resultados verificados

La ejecución de GitHub Actions **#206** finalizó correctamente sobre el commit `af5eb1cf2452628f77a88067933279a6a8575ecf` de la rama `feat/fastapi-backend`.

| Comprobación | Resultado |
|---|---:|
| Pruebas automatizadas | 50 aprobadas |
| Cobertura total de sentencias | 65.8% |
| Sentencias cubiertas | 1,811 de 2,752 |
| Umbral obligatorio | 60% — aprobado |
| Ruff | All checks passed |
| Migraciones PostgreSQL 16 | Aprobadas |
| Construcción de imagen Docker | Aprobada |
| Arranque del contenedor y health check | Aprobados |

Pytest registró una advertencia de compatibilidad de Starlette/httpx; no afectó el resultado de las pruebas. El artefacto `sgm-coverage-report` conserva los reportes HTML y XML de esta ejecución.

**Evidencia CI:** https://github.com/UPSGabriel/app-ing-software/actions/runs/52228963394

## Ejecución local

Con Docker Desktop activo y los servicios iniciados:

```powershell
.\scripts\start.ps1
.\scripts\test.ps1
```

El script aplica migraciones, ejecuta Pytest con el umbral del 60%, ejecuta Ruff y copia los reportes a:

- `reports/coverage/htmlcov/index.html`
- `reports/coverage/coverage.xml`

En GitHub Actions, el reporte se conserva como artefacto de la ejecución de CI.

## Uso responsable de IA

**Herramienta:** ChatGPT (GPT-6).

**Prompt utilizado:** “Genera pruebas unitarias con Pytest para `validate_quantity_for_unit(amount, unit)`. La regla es que los productos vendidos por unidad deben aceptar cantidades enteras y rechazar fracciones; los productos medidos en kg o litro deben aceptar cantidades fraccionarias. Verifica tanto el valor devuelto como la excepción esperada”.

**Respuesta obtenida (fragmento):**

```python
def test_unit_products_require_integer_quantities() -> None:
    assert validate_quantity_for_unit(Decimal("3.000"), "unidad") == Decimal("3.000")
    with pytest.raises(BusinessRuleError):
        validate_quantity_for_unit(Decimal("1.250"), "unidad")


@pytest.mark.parametrize("unit", ["kg", "litro"])
def test_weight_and_volume_allow_fractional_quantities(unit: str) -> None:
    assert validate_quantity_for_unit(Decimal("1.250"), unit) == Decimal("1.250")
```

**Revisión crítica (menos de 100 palabras):**

La propuesta verifica la regla principal mediante una aserción del valor aceptado y una excepción para cantidades fraccionarias por unidad. También compara el comportamiento de kg y litro. Sin embargo, comprobar únicamente el tipo de excepción no permite verificar el mensaje ni el campo que lo origina. Por ello se añadió una aserción sobre el mensaje de error y un caso para comprobar el nombre del campo personalizado. La prueba se contrastó con la implementación real del método y no se tomó la cobertura como sustituto de la validación funcional.

## Trazabilidad de la participación

La rúbrica solicita contribuciones verificables de los cuatro integrantes. Cada aporte debe quedar asociado a una rama, commit, Pull Request, revisión o evidencia real. La distribución de pruebas propuesta no se considera contribución completada hasta que el repositorio registre la participación correspondiente.
