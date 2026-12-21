$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if (-not (Test-Path ".env")) {
    throw "No existe .env. Ejecute primero .\scripts\start.ps1."
}

$Values = @{}
Get-Content ".env" | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)$') {
        $Values[$matches[1].Trim()] = $matches[2].Trim()
    }
}
$Database = if ($Values["POSTGRES_DB"]) { $Values["POSTGRES_DB"] } else { "sgm_db" }
$User = if ($Values["POSTGRES_USER"]) { $Values["POSTGRES_USER"] } else { "sgm" }
$BackupPath = if ($Values["BACKUP_DIR"]) { $Values["BACKUP_DIR"] } else { "backups" }
if ([System.IO.Path]::IsPathRooted($BackupPath)) {
    $BackupDirectory = $BackupPath
}
else {
    $BackupDirectory = Join-Path $ProjectRoot $BackupPath
}
New-Item -ItemType Directory -Force -Path $BackupDirectory | Out-Null

docker compose up -d db
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo iniciar PostgreSQL para realizar el respaldo."
}

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$FileName = "sgm_$Timestamp.dump"
$ContainerPath = "/tmp/$FileName"
$Destination = Join-Path $BackupDirectory $FileName

docker exec sgm-postgres pg_dump -U $User -d $Database -Fc -f $ContainerPath
if ($LASTEXITCODE -ne 0) {
    throw "pg_dump no pudo generar el respaldo."
}

docker cp "sgm-postgres:$ContainerPath" $Destination
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo copiar el respaldo al equipo."
}

docker exec sgm-postgres rm -f $ContainerPath | Out-Null
Write-Host "Respaldo creado: $Destination" -ForegroundColor Green
Write-Host "Conserve los respaldos durante el período de retención de 7 años." -ForegroundColor Yellow
