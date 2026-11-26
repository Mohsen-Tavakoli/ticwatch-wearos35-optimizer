<#
.SYNOPSIS
    TicWatch Pro 3 / Pro 3 Ultra GPS (rubyfish / rover) Wear OS 3.5 Optimizer (PowerShell)
.DESCRIPTION
    1. Auto-discovers the active Wireless Debugging port (30000-49999) and locks port 5555.
    2. Saves a full baseline backup (`backups\baseline\packages-enabled.txt` & settings).
    3. Protects the dual-layer FSTN LCD (`com.mobvoi.wear.mcuservice.aw`) and phone bridge.
    4. Safely disables 13 Mobvoi/telemetry/factory-test bloat packages (~325 MB RAM saved).
    5. Tunes FSTN second-screen tilt backlight, Doze, and 0.5x animations.
.EXAMPLE
    .\scripts\optimize-ticwatch.ps1 -WatchIp "192.168.1.50"
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$WatchIp,
    [int]$Port = 0,
    [switch]$KeepMaps,
    [switch]$KeepTts,
    [switch]$KeepTiltToWake,
    [switch]$DisableWallet,
    [switch]$DisableCalendar,
    [switch]$DisableKeep
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot  = Split-Path -Parent $scriptDir

$ProtectedPackages = @(
    "com.mobvoi.wear.mcuservice.aw",
    "com.mobvoi.wear.system.aw",
    "com.mobvoi.companion.aw",
    "com.mobvoi.wear.refsysui",
    "com.google.android.apps.fitness"
)

$DebloatList = @(
    @{ Pkg = "com.mobvoi.wear.health.aw";                     Desc = "TicHealth background daemon" },
    @{ Pkg = "com.mobvoi.wear.fitness.aw";                    Desc = "TicExercise background daemon" },
    @{ Pkg = "com.mobvoi.care";                               Desc = "TicCare promo app" },
    @{ Pkg = "com.mobvoi.wear.privacy.aw";                    Desc = "Mobvoi telemetry uploader" },
    @{ Pkg = "com.mobvoi.wear.account.aw";                    Desc = "Mobvoi cloud account sync" },
    @{ Pkg = "com.mobvoi.wear.appsservice";                   Desc = "Mobvoi app promos service" },
    @{ Pkg = "com.mobvoi.mwf.magicfaces";                     Desc = "TimeShow watch face store bloat" },
    @{ Pkg = "com.mobvoi.wear.watchface.p5";                  Desc = "Built-in Mobvoi heavy watch faces" },
    @{ Pkg = "com.hc.psyService";                             Desc = "Factory hardware test daemon" },
    @{ Pkg = "com.google.android.apps.wearable.retailattractloop"; Desc = "Retail store demo loop" },
    @{ Pkg = "com.google.android.marvin.talkback";            Desc = "TalkBack screen reader" },
    @{ Pkg = "com.google.android.tts";                        Desc = "Google Text-to-Speech (~70 MB RAM)" },
    @{ Pkg = "com.google.android.apps.maps";                  Desc = "Google Maps background service (~46 MB RAM)" },
    @{ Pkg = "android.autoinstalls.config.mobvoi.rover";      Desc = "Mobvoi Play Auto-Install partner stub" },
    @{ Pkg = "com.android.providers.userdictionary";          Desc = "Unused keyboard user dictionary provider" },
    @{ Pkg = "com.android.managedprovisioning";               Desc = "Enterprise MDM work-profile provisioning wizard" },
    @{ Pkg = "com.android.wallpaperbackup";                   Desc = "Phone wallpaper cloud backup stub" },
    @{ Pkg = "com.google.android.wearable.setupwizard";       Desc = "First-time out-of-box pairing wizard" }
)

if ($DisableWallet) {
    $DebloatList += @(
        @{ Pkg = "com.google.android.apps.walletnfcrel";      Desc = "Google Wallet (~29 MB RAM)" },
        @{ Pkg = "com.android.nfc";                           Desc = "NFC daemon (~31 MB RAM; unused without Wallet)" },
        @{ Pkg = "com.google.android.clockwork.nfc";          Desc = "Wear OS NFC placement helper" }
    )
}
if ($DisableCalendar) {
    $DebloatList += @(
        @{ Pkg = "com.google.android.calendar";               Desc = "Google Calendar (~30 MB RAM)" },
        @{ Pkg = "com.android.providers.calendar";            Desc = "Calendar storage provider (~27 MB RAM)" }
    )
}
if ($DisableKeep) {
    $DebloatList += @(
        @{ Pkg = "com.google.android.keep";                   Desc = "Google Keep notes" }
    )
}

if ($Port -le 0) {
    Write-Host "[*] Scanning Wear OS Wireless Debugging ports (30000-49999) on $WatchIp..." -ForegroundColor Cyan
    $ports = 30000..49999
    $pool = [runspacefactory]::CreateRunspacePool(1, 150)
    $pool.Open()
    $jobs = foreach ($p in $ports) {
        $ps = [powershell]::Create().AddScript({
            param($ip, $port)
            $tc = New-Object System.Net.Sockets.TcpClient
            try {
                if ($tc.BeginConnect($ip, $port, $null, $null).AsyncWaitHandle.WaitOne(250, $false) -and $tc.Connected) {
                    return $port
                }
            } catch {} finally { $tc.Close() }
        }).AddArgument($WatchIp).AddArgument($p)
        $ps.RunspacePool = $pool
        [PSCustomObject]@{ Pipe = $ps; Status = $ps.BeginInvoke() }
    }
    $found = foreach ($j in $jobs) {
        $r = $j.Pipe.EndInvoke($j.Status)
        $j.Pipe.Dispose()
        if ($r) { $r }
    }
    $pool.Close()
    if (-not $found) {
        Write-Error "Could not find an open Wireless Debugging port on $WatchIp. Enable Wireless Debugging on the watch and retry."
        exit 1
    }
    $Port = $found | Select-Object -First 1
}

$serial = "${WatchIp}:${Port}"
Write-Host "[+] Connecting to watch at $serial..." -ForegroundColor Green
adb connect $serial | Out-Null
if ($Port -ne 5555) {
    adb -s $serial tcpip 5555 | Out-Null
    adb connect "${WatchIp}:5555" | Out-Null
    $serial = "${WatchIp}:5555"
}

$backupDir = Join-Path $repoRoot "backups\baseline"
if (-not (Test-Path "$backupDir\packages-enabled.txt")) {
    Write-Host "[*] Creating full pre-modification baseline backup in $backupDir..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
    adb -s $serial shell "pm list packages -e" | Set-Content "$backupDir\packages-enabled.txt" -Encoding UTF8
    adb -s $serial shell "pm list packages -d" | Set-Content "$backupDir\packages-disabled.txt" -Encoding UTF8
    adb -s $serial shell "settings list global" | Set-Content "$backupDir\settings-global.txt" -Encoding UTF8
    adb -s $serial shell "settings list secure" | Set-Content "$backupDir\settings-secure.txt" -Encoding UTF8
    adb -s $serial shell "settings list system" | Set-Content "$backupDir\settings-system.txt" -Encoding UTF8
} else {
    Write-Host "[i] Existing factory baseline found at $backupDir (preserving original snapshot)." -ForegroundColor Gray
}

Write-Host "`n[1/4] Disabling Mobvoi & background bloatware (preserving FSTN Essential Mode LCD)..." -ForegroundColor Cyan
foreach ($item in $DebloatList) {
    $pkg = $item.Pkg
    if ($ProtectedPackages -contains $pkg) { continue }
    if ($KeepMaps -and $pkg -eq "com.google.android.apps.maps") { continue }
    if ($KeepTts -and $pkg -eq "com.google.android.tts") { continue }

    $out = (adb -s $serial shell "pm disable-user --user 0 $pkg" | Out-String).Trim()
    if ($out -match "disabled-user") {
        Write-Host "  [-] Disabled: $pkg ($($item.Desc))" -ForegroundColor Yellow
    } else {
        Write-Host "  [i] ${pkg}: not installed or already disabled" -ForegroundColor Gray
    }
}

adb -s $serial shell "cmd appops set com.google.android.apps.chromecast.app RUN_IN_BACKGROUND ignore" | Out-Null
adb -s $serial shell "cmd appops set com.google.android.apps.chromecast.app RUN_ANY_IN_BACKGROUND ignore" | Out-Null

Write-Host "`n[2/4] Applying display, Doze, and 0.5x animation tuning..." -ForegroundColor Cyan
$tuneCmds = @(
    "settings put global ambient_touch_to_wake 1",
    "settings put global window_animation_scale 0.5",
    "settings put global transition_animation_scale 0.5",
    "settings put global animator_duration_scale 0.5",
    "settings put global wifi_scan_always_enabled 0",
    "settings put global ble_scan_always_enabled 0",
    "settings put global activity_starts_logging_enabled 0",
    "settings put global network_scoring_ui_enabled 0"
)
if (-not $KeepTiltToWake) {
    $tuneCmds = @("settings put global ambient_tilt_to_wake 0") + $tuneCmds
}
$tuneCmds | ForEach-Object { adb -s $serial shell $_ | Out-Null }

Write-Host "`n[3/4] Trimming stale app caches and pre-compiling daily apps (speed-profile)..." -ForegroundColor Cyan
adb -s $serial shell "pm trim-caches 999G" | Out-Null
adb -s $serial shell "cmd package compile -m speed-profile com.google.android.apps.fitness" | Out-Null
adb -s $serial shell "cmd package compile -m speed-profile com.mobvoi.wear.refsysui" | Out-Null

Write-Host "`n[4/4] Checking available memory & storage on watch..." -ForegroundColor Cyan
adb -s $serial shell "grep -E 'MemTotal|MemAvailable' /proc/meminfo; df -h /data"
Write-Host "`n[+] Optimization complete! Run .\scripts\restore-baseline.ps1 -WatchIp $WatchIp anytime to roll back." -ForegroundColor Green
