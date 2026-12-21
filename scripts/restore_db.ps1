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

docker compose stop api
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo detener la API."
}

docker cp (Resolve-Path $BackupFile).Path "sgm-postgres:$ContainerPath"
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo copiar el archivo de respaldo al contenedor."
}

docker exec sgm-postgres pg_restore --clean --if-exists --no-owner -U $User -d $Database $ContainerPath
if ($LASTEXITCODE -ne 0) {
    docker compose start api
    throw "Falló la restauración de PostgreSQL."
}

docker exec sgm-postgres rm -f $ContainerPath | Out-Null
docker compose start api
if ($LASTEXITCODE -ne 0) {
    throw "La base fue restaurada, pero no se pudo iniciar la API."
}
Write-Host "Restauración completada. Verifique la API y los datos." -ForegroundColor Green
