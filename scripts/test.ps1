$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

docker compose exec api pytest -q
if ($LASTEXITCODE -ne 0) {
    throw "Fallaron las pruebas automatizadas."
}

docker compose exec api ruff check .
if ($LASTEXITCODE -ne 0) {
    throw "Ruff encontró problemas de calidad en el código."
}

Write-Host "Pruebas y análisis estático completados correctamente." -ForegroundColor Green
