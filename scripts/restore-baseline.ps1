<#
.SYNOPSIS
    Restores the TicWatch Pro 3 / Pro 3 Ultra GPS (rubyfish / rover) to its baseline state.
.DESCRIPTION
    Re-enables any packages that were enabled in `backups\baseline\packages-enabled.txt`
    and restores stock animation scale settings.
.EXAMPLE
    .\scripts\restore-baseline.ps1 -WatchIp "192.168.1.50"
    .\scripts\restore-baseline.ps1 -WatchIp "192.168.1.50" -Port 5555
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$WatchIp,
    [int]$Port = 5555
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot  = Split-Path -Parent $scriptDir
$backupDir = Join-Path $repoRoot "backups\baseline"

if (-not (Test-Path "$backupDir\packages-enabled.txt")) {
    Write-Error "Baseline backup not found at $backupDir"
    exit 1
}

$watchAddress = "${WatchIp}:${Port}"
Write-Host "[*] Connecting to watch at $watchAddress..." -ForegroundColor Cyan
adb connect $watchAddress | Out-Null

$baselineEnabled = Get-Content "$backupDir\packages-enabled.txt" | ForEach-Object { ($_ -replace "^package:", "").Trim() } | Where-Object { $_ -ne "" }
$currentDisabled = adb -s $watchAddress shell "pm list packages -d" | ForEach-Object { ($_ -replace "^package:", "").Trim() } | Where-Object { $_ -ne "" }

foreach ($pkg in $currentDisabled) {
    if ($baselineEnabled -contains $pkg) {
        Write-Host "  [+] Restoring (enabling) package: $pkg" -ForegroundColor Yellow
        adb -s $watchAddress shell "pm enable $pkg"
    }
}

Write-Host "[*] Restoring stock animation scales..." -ForegroundColor Cyan
adb -s $watchAddress shell "settings put global window_animation_scale 1.0"
adb -s $watchAddress shell "settings put global transition_animation_scale 1.0"
adb -s $watchAddress shell "settings put global animator_duration_scale 1.0"

Write-Host "[+] Baseline restore complete!" -ForegroundColor Green
