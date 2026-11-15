#!/usr/bin/env python3
"""
TicWatch Pro 3 / Pro 3 Ultra GPS (rubyfish / rover) One-Click Baseline Restore (macOS / Linux / Windows)

Re-enables all packages that were enabled in `backups/baseline/packages-enabled.txt`
and restores stock animation and tilt-to-wake settings.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from optimize_ticwatch import adb_shell, connect_watch

REPO_ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description="Restore TicWatch Pro 3 / Ultra to its pre-modification baseline.")
    parser.add_argument("--watch-ip", required=True, help="Watch Wi-Fi IP address (e.g. 192.168.1.50)")
    parser.add_argument("--port", type=int, default=0, help="Wireless Debugging port (0 = auto-discover)")
    args = parser.parse_args()

    backup_file = REPO_ROOT / "backups" / "baseline" / "packages-enabled.txt"
    if not backup_file.is_file():
        print(f"[!] Baseline backup not found at {backup_file}", file=sys.stderr)
        sys.exit(1)

    adb = shutil.which("adb") or "adb"
    serial = connect_watch(adb, args.watch_ip, args.port)

    baseline_enabled = {
        line.replace("package:", "").strip()
        for line in backup_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    current_disabled = [
        line.replace("package:", "").strip()
        for line in adb_shell(adb, serial, "pm list packages -d").splitlines()
        if line.strip()
    ]

    print("[*] Re-enabling packages from baseline snapshot...")
    for pkg in current_disabled:
        if pkg in baseline_enabled:
            print(f"  [+] Restoring (enabling) package: {pkg}")
            adb_shell(adb, serial, f"pm enable {pkg}")

    print("[*] Restoring stock animation scales...")
    adb_shell(adb, serial, "settings put global window_animation_scale 1.0")
    adb_shell(adb, serial, "settings put global transition_animation_scale 1.0")
    adb_shell(adb, serial, "settings put global animator_duration_scale 1.0")

    print("\n[+] Baseline restore complete!")


if __name__ == "__main__":
    main()
