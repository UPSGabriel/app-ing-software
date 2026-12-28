param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if (-not [System.IO.Path]::IsPathRooted($BackupFile)) {
    $Candidate = Join-Path $ProjectRoot $BackupFile
    if (-not (Test-Path $Candidate) -and (Test-Path ".env")) {
        $BackupPath = "backups"
        Get-Content ".env" | ForEach-Object {
            if ($_ -match '^\s*BACKUP_DIR=(.*)$') {
                $BackupPath = $matches[1].Trim()
            }
        }
        if ([System.IO.Path]::IsPathRooted($BackupPath)) {
            $BackupDirectory = $BackupPath
        }
        else {
            $BackupDirectory = Join-Path $ProjectRoot $BackupPath
        }
        $Candidate = Join-Path $BackupDirectory $BackupFile
    }
    $BackupFile = $Candidate
}

if (-not (Test-Path $BackupFile)) {
    throw "No se encontró el archivo de respaldo: $BackupFile"
}
if (-not (Test-Path ".env")) {
    throw "No existe .env. Ejecute primero .\scripts\start.ps1."
}

$Confirmation = Read-Host "Esta operación reemplazará los datos actuales. Escriba RESTAURAR para continuar"
if ($Confirmation -ne "RESTAURAR") {
    Write-Host "Restauración cancelada."
    exit 0
}

$Values = @{}
Get-Content ".env" | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)$') {
        $Values[$matches[1].Trim()] = $matches[2].Trim()
    }
}
$Database = if ($Values["POSTGRES_DB"]) { $Values["POSTGRES_DB"] } else { "sgm_db" }
$User = if ($Values["POSTGRES_USER"]) { $Values["POSTGRES_USER"] } else { "sgm" }
$ContainerPath = "/tmp/sgm_restore.dump"
$ApiStopped = $false

docker compose up -d db
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo iniciar PostgreSQL para restaurar el respaldo."
}

try {
    docker compose stop api
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo detener la API."
    }
    $ApiStopped = $true

    docker cp (Resolve-Path $BackupFile).Path "sgm-postgres:$ContainerPath"
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo copiar el archivo de respaldo al contenedor."
    }

    docker exec sgm-postgres pg_restore --single-transaction --exit-on-error --clean --if-exists --no-owner -U $User -d $Database $ContainerPath
    if ($LASTEXITCODE -ne 0) {
        throw "Falló la restauración de PostgreSQL. La transacción se revirtió y la base anterior se conserva."
    }

    Write-Host "Restauración de PostgreSQL completada." -ForegroundColor Green
}
finally {
    docker exec sgm-postgres rm -f $ContainerPath 2>$null | Out-Null
    if ($ApiStopped) {
        docker compose start api
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "La base se restauró o se mantuvo sin cambios, pero la API no pudo reiniciarse."
        }
    }
}

Write-Host "Verifique /api/v1/health y los datos restaurados." -ForegroundColor Green
