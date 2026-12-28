$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "=== Sistema de Gestión de Minimercado ===" -ForegroundColor Cyan

function New-RandomHex([int]$ByteCount) {
    $Bytes = New-Object byte[] $ByteCount
    $Generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $Generator.GetBytes($Bytes)
    }
    finally {
        $Generator.Dispose()
    }
    return [System.BitConverter]::ToString($Bytes).Replace("-", "")
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}

$Environment = Get-Content ".env" -Raw
$SecretMatch = [regex]::Match($Environment, '(?m)^SECRET_KEY=(.*)$')
$PasswordMatch = [regex]::Match($Environment, '(?m)^POSTGRES_PASSWORD=(.*)$')
$SecretValue = if ($SecretMatch.Success) { $SecretMatch.Groups[1].Value.Trim() } else { "" }
$PasswordValue = if ($PasswordMatch.Success) { $PasswordMatch.Groups[1].Value.Trim() } else { "" }
$SecretsChanged = $false

if ([string]::IsNullOrWhiteSpace($SecretValue) -or $SecretValue -eq "change-this-development-secret-before-deployment" -or $SecretValue.Length -lt 32) {
    $SecretKey = New-RandomHex 48
    if ($SecretMatch.Success) {
        $Environment = [regex]::Replace($Environment, '(?m)^SECRET_KEY=.*$', "SECRET_KEY=$SecretKey")
    }
    else {
        $Environment += "`r`nSECRET_KEY=$SecretKey"
    }
    $SecretsChanged = $true
}

if ([string]::IsNullOrWhiteSpace($PasswordValue) -or $PasswordValue -eq "sgm_dev_password" -or $PasswordValue.Length -lt 24) {
    $DatabasePassword = New-RandomHex 24
    if ($PasswordMatch.Success) {
        $Environment = [regex]::Replace($Environment, '(?m)^POSTGRES_PASSWORD=.*$', "POSTGRES_PASSWORD=$DatabasePassword")
    }
    else {
        $Environment += "`r`nPOSTGRES_PASSWORD=$DatabasePassword"
    }
    $SecretsChanged = $true
}

if ($SecretsChanged) {
    Set-Content -Path ".env" -Value $Environment -Encoding ASCII
    Write-Host "Se generaron secretos locales aleatorios en .env." -ForegroundColor Yellow
}

docker compose version | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose no está disponible. Abra Docker Desktop e inténtelo nuevamente."
}

Write-Host "Construyendo e iniciando PostgreSQL y la API..." -ForegroundColor Cyan
docker compose up -d --build
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron iniciar los servicios. Revise Docker Desktop."
}

$Healthy = $false
for ($Attempt = 1; $Attempt -le 60; $Attempt++) {
    $Status = docker inspect --format '{{.State.Health.Status}}' sgm-api 2>$null
    if ($Status -eq "healthy") {
        $Healthy = $true
        break
    }
    $ContainerState = docker inspect --format '{{.State.Status}}' sgm-api 2>$null
    if ($ContainerState -eq "exited" -or $ContainerState -eq "dead") {
        docker compose logs --tail 80 api
        throw "La API no pudo iniciar. Se muestran arriba los registros del contenedor."
    }
    Start-Sleep -Seconds 2
}

if (-not $Healthy) {
    docker compose logs --tail 80 api db
    throw "La API no alcanzó el estado saludable en 120 segundos."
}

Write-Host "Verificando el administrador inicial..." -ForegroundColor Cyan
docker compose exec api python -m app.scripts.create_admin
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo completar la configuración inicial del administrador."
}

Write-Host ""
Write-Host "SGM API está disponible:" -ForegroundColor Green
Write-Host "  Swagger: http://localhost:8000/docs"
Write-Host "  ReDoc:   http://localhost:8000/redoc"
Write-Host "  Health:  http://localhost:8000/api/v1/health"
Write-Host ""
Write-Host "Para detener los contenedores sin borrar la base de datos, ejecute .\scripts\stop.ps1."
