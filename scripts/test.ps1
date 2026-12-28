$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "Aplicando migraciones de PostgreSQL..." -ForegroundColor Cyan
docker compose exec -T api alembic upgrade head
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron aplicar las migraciones antes de las pruebas."
}

Write-Host "Ejecutando pruebas unitarias y cobertura mínima del 60%..." -ForegroundColor Cyan
docker compose exec -T api sh -c "mkdir -p /tmp/sgm-coverage && COVERAGE_FILE=/tmp/sgm-coverage/.coverage pytest -q -p no:cacheprovider --cov-report=html:/tmp/sgm-coverage/htmlcov --cov-report=xml:/tmp/sgm-coverage/coverage.xml"
if ($LASTEXITCODE -ne 0) {
    throw "Fallaron las pruebas o la cobertura quedó por debajo del 60%."
}

$CoverageOutput = Join-Path $ProjectRoot "reports\coverage"
$HtmlReportPath = Join-Path $CoverageOutput "htmlcov"
$XmlReportPath = Join-Path $CoverageOutput "coverage.xml"

if (Test-Path $CoverageOutput) {
    Remove-Item -Recurse -Force $CoverageOutput
}
New-Item -ItemType Directory -Force -Path $CoverageOutput | Out-Null

docker compose cp api:/tmp/sgm-coverage/htmlcov $HtmlReportPath
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo copiar el reporte HTML de cobertura."
}

docker compose cp api:/tmp/sgm-coverage/coverage.xml $XmlReportPath
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo copiar el reporte XML de cobertura."
}

Write-Host "Ejecutando análisis estático de Ruff (caché deshabilitada)..." -ForegroundColor Cyan
docker compose exec -T api ruff check --no-cache .
if ($LASTEXITCODE -ne 0) {
    throw "Ruff encontró problemas de calidad en el código."
}

Write-Host "Migraciones, pruebas, cobertura y análisis estático completados correctamente." -ForegroundColor Green
Write-Host "Reporte HTML: reports/coverage/htmlcov/index.html" -ForegroundColor Green
Write-Host "Reporte XML: reports/coverage/coverage.xml" -ForegroundColor Green
