param(
    [string]$BackupDirectory = ".\backups",
    [string]$Database = "sgm_db",
    [string]$User = "sgm",
    [int]$RetentionDays = 30
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $BackupDirectory | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$file = Join-Path $BackupDirectory "sgm-$timestamp.dump"

docker exec sgm-postgres pg_dump -U $User -d $Database -Fc -f "/tmp/sgm-$timestamp.dump"
docker cp "sgm-postgres:/tmp/sgm-$timestamp.dump" $file
docker exec sgm-postgres rm "/tmp/sgm-$timestamp.dump"
Get-ChildItem $BackupDirectory -Filter "sgm-*.dump" |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$RetentionDays) } |
    Remove-Item -Force

Write-Host "Respaldo creado: $file"
