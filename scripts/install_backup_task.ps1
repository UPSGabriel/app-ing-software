param(
    [string]$TaskName = "SGM-Database-Backup",
    [string]$Time = "02:00"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackupScript = Join-Path $PSScriptRoot "backup_db.ps1"
$PowerShell = (Get-Command powershell.exe).Source
$Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $BackupScript + '"'
$Action = New-ScheduledTaskAction -Execute $PowerShell -Argument $Arguments
$Trigger = New-ScheduledTaskTrigger -Daily -At $Time
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Respaldo diario de PostgreSQL del SGM en $ProjectRoot" -Force | Out-Null
Write-Host "Tarea programada '$TaskName' registrada diariamente a las $Time." -ForegroundColor Green
