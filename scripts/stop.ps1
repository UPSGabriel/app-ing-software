$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

docker compose down
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron detener los servicios."
}
Write-Host "Servicios detenidos. Los datos de PostgreSQL se conservaron en el volumen." -ForegroundColor Green
