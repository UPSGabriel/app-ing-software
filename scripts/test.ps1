$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "Aplicando migraciones de PostgreSQL..." -ForegroundColor Cyan
docker compose exec -T api alembic upgrade head
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron aplicar las migraciones antes de las pruebas."
}

Write-Host "Ejecutando pruebas automatizadas (caché deshabilitada)..." -ForegroundColor Cyan
docker compose exec -T api pytest -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) {
    throw "Fallaron las pruebas automatizadas."
}

Write-Host "Ejecutando análisis estático de Ruff (caché deshabilitada)..." -ForegroundColor Cyan
docker compose exec -T api ruff check --no-cache .
if ($LASTEXITCODE -ne 0) {
    throw "Ruff encontró problemas de calidad en el código."
}

Write-Host "Migraciones, pruebas y análisis estático completados correctamente." -ForegroundColor Green
