$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

docker compose exec api alembic upgrade head
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron aplicar las migraciones antes de las pruebas."
}

docker compose exec api pytest -q
if ($LASTEXITCODE -ne 0) {
    throw "Fallaron las pruebas automatizadas."
}

docker compose exec api ruff check .
if ($LASTEXITCODE -ne 0) {
    throw "Ruff encontró problemas de calidad en el código."
}

Write-Host "Migraciones, pruebas y análisis estático completados correctamente." -ForegroundColor Green
