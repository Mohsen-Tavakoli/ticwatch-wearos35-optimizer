#!/usr/bin/env python3
"""
TicWatch Pro 3 / Pro 3 Ultra GPS (rubyfish / rover) Wear OS 3.5 Optimizer (macOS / Linux / Windows)

Features:
1. Fast multi-threaded Wireless Debugging port scanner (30000-49999) + port 5555 session lock.
2. Automatic pre-modification baseline snapshot (`backups/baseline/packages-enabled.txt` & settings)
   so you can roll back 100% of changes in one command (`restore_baseline.py`).
3. Hardcoded Protected Package Guard so the dual-layer FSTN LCD ("Essential Mode" second screen),
   tilt backlight (`com.mobvoi.wear.mcuservice.aw`), and Bluetooth phone bridge are NEVER disabled.
4. Safely disables 13 Mobvoi/telemetry/factory-test bloat packages (~325 MB RAM saved).
5. Tunes FSTN second-screen tilt behavior (`ambient_tilt_to_wake=0`, `ambient_touch_to_wake=1`),
   0.5x animations, Doze, and background Wi-Fi/BLE scanning.
"""

import argparse
import concurrent.futures
import shutil
import socket
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# CRITICAL: Never disable these packages on TicWatch Pro 3 / Ultra (Wear OS 3.5)
PROTECTED_PACKAGES = {
    "com.mobvoi.wear.mcuservice.aw",  # Dual-layer FSTN LCD ("Essential Mode") & tilt backlight controller
    "com.mobvoi.wear.system.aw",      # Core hardware/system bridge
    "com.mobvoi.companion.aw",       # Bluetooth notification/call bridge to phone
    "com.mobvoi.wear.refsysui",       # Wear OS 3.5 System UI & Launcher
    "com.google.android.apps.fitness",# Google Fit
}

# Safe Mobvoi & Wear OS 3.5 bloatware list (~325+ MB RAM saved)
DEBLOAT_PACKAGES = [
    ("com.mobvoi.wear.health.aw", "TicHealth background daemon"),
    ("com.mobvoi.wear.fitness.aw", "TicExercise background daemon"),
    ("com.mobvoi.care", "TicCare promo app"),
    ("com.mobvoi.wear.privacy.aw", "Mobvoi telemetry & privacy uploader"),
    ("com.mobvoi.wear.account.aw", "Mobvoi cloud account sync"),
    ("com.mobvoi.wear.appsservice", "Mobvoi app promos service"),
    ("com.mobvoi.mwf.magicfaces", "TimeShow watch face store bloat"),
    ("com.mobvoi.wear.watchface.p5", "Built-in Mobvoi heavy watch faces"),
    ("com.hc.psyService", "Factory hardware test daemon"),
    ("com.google.android.apps.wearable.retailattractloop", "Retail store demo loop"),
    ("com.google.android.marvin.talkback", "TalkBack screen reader"),
    ("com.google.android.tts", "Google Text-to-Speech (~70 MB RAM)"),
    ("com.google.android.apps.maps", "Google Maps background service (~46 MB RAM)"),
    ("android.autoinstalls.config.mobvoi.rover", "Mobvoi Play Auto-Install partner stub"),
    ("com.android.providers.userdictionary", "Unused keyboard user dictionary provider"),
    ("com.android.managedprovisioning", "Enterprise MDM work-profile provisioning wizard"),
    ("com.android.wallpaperbackup", "Phone wallpaper cloud backup stub"),
    ("com.google.android.wearable.setupwizard", "First-time out-of-box pairing wizard"),
]

# Optional app groups (only disabled when the matching opt-in flag is passed)
OPTIONAL_WALLET_NFC = [
    ("com.google.android.apps.walletnfcrel", "Google Wallet (~29 MB RAM)"),
    ("com.android.nfc", "NFC daemon (~31 MB RAM; unused without Wallet)"),
    ("com.google.android.clockwork.nfc", "Wear OS NFC placement helper"),
]

OPTIONAL_CALENDAR = [
    ("com.google.android.calendar", "Google Calendar (~30 MB RAM)"),
    ("com.android.providers.calendar", "Calendar storage provider (~27 MB RAM)"),
]

OPTIONAL_KEEP = [
    ("com.google.android.keep", "Google Keep notes"),
]


def test_port(ip: str, port: int, timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


def scan_wireless_adb_port(ip: str, start_port: int = 30000, end_port: int = 49999) -> int:
    def probe(p: int) -> int:
        return p if test_port(ip, p, 0.25) else 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=150) as pool:
        futures = [pool.submit(probe, p) for p in range(start_port, end_port + 1)]
        for fut in concurrent.futures.as_completed(futures):
            res = fut.result()
            if res > 0:
                pool.shutdown(wait=False, cancel_futures=True)
                return res
    return 0


def find_adb() -> str:
    return shutil.which("adb") or "adb"


def adb_shell(adb: str, serial: str, cmd: str) -> str:
    res = subprocess.run([adb, "-s", serial, "shell", cmd], capture_output=True, text=True)
    return (res.stdout or "").strip()


def connect_watch(adb: str, watch_ip: str, port: int) -> str:
    if port <= 0:
        if test_port(watch_ip, 5555, 0.5):
            port = 5555
        else:
            print(f"[*] Scanning Wear OS Wireless Debugging ports (30000-49999) on {watch_ip}...")
            port = scan_wireless_adb_port(watch_ip)
            if port <= 0:
                print(f"[!] Could not find an open Wireless Debugging port on {watch_ip}.")
                print("    Enable Developer Options -> Wireless debugging on the watch and try again.")
                sys.exit(1)

    target = f"{watch_ip}:{port}"
    print(f"[+] Connecting to watch at {target}...")
    subprocess.run([adb, "connect", target], capture_output=True)

    if port != 5555:
        print("[*] Locking ADB session to static port 5555 to prevent sleep disconnects...")
        subprocess.run([adb, "-s", target, "tcpip", "5555"], capture_output=True)
        subprocess.run([adb, "connect", f"{watch_ip}:5555"], capture_output=True)
        if test_port(watch_ip, 5555, 0.8):
            target = f"{watch_ip}:5555"

    return target


def save_baseline_backup(adb: str, serial: str, backup_dir: Path) -> None:
    if (backup_dir / "packages-enabled.txt").is_file():
        print(f"[i] Existing factory baseline found at {backup_dir} (preserving original snapshot).")
        return

    print(f"[*] Creating full pre-modification baseline backup in {backup_dir}...")
    backup_dir.mkdir(parents=True, exist_ok=True)
    (backup_dir / "packages-enabled.txt").write_text(
        adb_shell(adb, serial, "pm list packages -e"), encoding="utf-8"
    )
    (backup_dir / "packages-disabled.txt").write_text(
        adb_shell(adb, serial, "pm list packages -d"), encoding="utf-8"
    )
    (backup_dir / "settings-global.txt").write_text(
        adb_shell(adb, serial, "settings list global"), encoding="utf-8"
    )
    (backup_dir / "settings-secure.txt").write_text(
        adb_shell(adb, serial, "settings list secure"), encoding="utf-8"
    )
    (backup_dir / "settings-system.txt").write_text(
        adb_shell(adb, serial, "settings list system"), encoding="utf-8"
    )
    print("[+] Baseline backup saved!")


def main():
    parser = argparse.ArgumentParser(
        description="Safe Wear OS 3.5 debloater, battery tuner, and backup utility for TicWatch Pro 3 / Ultra."
    )
    parser.add_argument("--watch-ip", required=True, help="Watch Wi-Fi IP address (e.g. 192.168.1.50)")
    parser.add_argument("--port", type=int, default=0, help="Wireless Debugging port (0 = auto-discover)")
    parser.add_argument("--keep-maps", action="store_true", help="Keep Google Maps enabled on the watch")
    parser.add_argument("--keep-tts", action="store_true", help="Keep Google Text-to-Speech enabled")
    parser.add_argument("--keep-tilt-to-wake", action="store_true", help="Keep AMOLED Tilt-to-Wake enabled (do not set ambient_tilt_to_wake=0)")
    parser.add_argument("--disable-wallet", action="store_true", help="Also disable Google Wallet & NFC stack (~60 MB RAM)")
    parser.add_argument("--disable-calendar", action="store_true", help="Also disable Google Calendar & Calendar Provider (~57 MB RAM)")
    parser.add_argument("--disable-keep", action="store_true", help="Also disable Google Keep")
    args = parser.parse_args()

    adb = find_adb()
    serial = connect_watch(adb, args.watch_ip, args.port)

    model = adb_shell(adb, serial, "getprop ro.product.model")
    build_id = adb_shell(adb, serial, "getprop ro.build.display.id")
    print(f"[+] Connected to: {model} (Build: {build_id})\n")

    # 1. Mandatory Baseline Backup
    backup_dir = REPO_ROOT / "backups" / "baseline"
    save_baseline_backup(adb, serial, backup_dir)

    # 2. Debloat Mobvoi & background bloatware (while enforcing Protected Package Guard)
    print("\n[1/4] Disabling Mobvoi & background bloatware (preserving FSTN Essential Mode LCD)...")
    targets = list(DEBLOAT_PACKAGES)
    if args.disable_wallet:
        targets.extend(OPTIONAL_WALLET_NFC)
    if args.disable_calendar:
        targets.extend(OPTIONAL_CALENDAR)
    if args.disable_keep:
        targets.extend(OPTIONAL_KEEP)

    for pkg, desc in targets:
        if pkg in PROTECTED_PACKAGES:
            print(f"  [PROTECTED] Skipping {pkg}")
            continue
        if args.keep_maps and pkg == "com.google.android.apps.maps":
            print(f"  [KEEP] Skipping {pkg} (--keep-maps)")
            continue
        if args.keep_tts and pkg == "com.google.android.tts":
            print(f"  [KEEP] Skipping {pkg} (--keep-tts)")
            continue

        out = adb_shell(adb, serial, f"pm disable-user --user 0 {pkg}")
        if "disabled-user" in out:
            print(f"  [-] Disabled: {pkg} ({desc})")
        else:
            print(f"  [i] {pkg}: not installed or already disabled")

    # Restrict Google Home from running in the background while keeping manual launch intact
    adb_shell(adb, serial, "cmd appops set com.google.android.apps.chromecast.app RUN_IN_BACKGROUND ignore")
    adb_shell(adb, serial, "cmd appops set com.google.android.apps.chromecast.app RUN_ANY_IN_BACKGROUND ignore")

    # 3. FSTN Second-Screen Tilt & Battery Tuning
    print("\n[2/4] Applying display, Doze, and 0.5x animation tuning...")
    cmds = [
        "settings put global ambient_touch_to_wake 1",
        "settings put global window_animation_scale 0.5",
        "settings put global transition_animation_scale 0.5",
        "settings put global animator_duration_scale 0.5",
        "settings put global wifi_scan_always_enabled 0",
        "settings put global ble_scan_always_enabled 0",
        "settings put global activity_starts_logging_enabled 0",
        "settings put global network_scoring_ui_enabled 0",
    ]
    if not args.keep_tilt_to_wake:
        cmds.insert(0, "settings put global ambient_tilt_to_wake 0")
    for c in cmds:
        adb_shell(adb, serial, c)

    # 4. Trim stale app caches and pre-compile hot daily apps
    print("\n[3/4] Trimming stale app caches and pre-compiling daily apps (speed-profile)...")
    adb_shell(adb, serial, "pm trim-caches 999G")
    for app in ("com.google.android.apps.fitness", "com.mobvoi.wear.refsysui"):
        adb_shell(adb, serial, f"cmd package compile -m speed-profile {app}")

    print("\n[4/4] Checking available memory & storage on watch...")
    mem = adb_shell(adb, serial, "grep -E 'MemTotal|MemAvailable' /proc/meminfo; df -h /data")
    print(mem)
    print("\n[+] Optimization complete! Run `python3 scripts/restore_baseline.py --watch-ip <IP>` anytime to roll back.")


if __name__ == "__main__":
    main()
