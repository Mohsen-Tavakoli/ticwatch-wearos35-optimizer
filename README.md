# TicWatch Pro 3 / Ultra Wear OS 3.5 Optimizer (`ticwatch-wearos35-optimizer`)

**Safe debloater, battery/RAM optimizer, one-click baseline restore, and Bottom-Right Button remapper for TicWatch Pro 3 / Pro 3 Ultra GPS (`rubyfish` / `rover`) running Wear OS 3.5.**

When Mobvoi updated the TicWatch Pro 3 series to **Wear OS 3.5 (Android 11 / API 30)**, it bundled heavy background daemons (`TicHealth`, `TicExercise`, `TicCare`, `TimeShow`, telemetry, and factory test services) that consume **~325 MB of RAM** and drain battery—and locked the **bottom-right hardware button** so long-pressing it does nothing once Google Assistant is removed.

Even worse, blindly disabling Mobvoi packages can break the **dual-layer FSTN LCD ("Essential Mode") second screen** if `com.mobvoi.wear.mcuservice.aw` is touched. This toolkit provides a safe, reversible, cross-platform (**Python 3 for macOS / Linux / Windows** + **PowerShell**) optimization suite.

---

## ✨ Features

- **🛡️ Automatic Pre-Modification Backup & One-Click Restore**: Saves your watch's exact enabled/disabled package list and system settings to `backups/baseline/` before making any change, so you can roll back 100% of changes in one command.
- **⌚ Dual-Layer FSTN LCD Protection Guard**: Hardcodes protection for `com.mobvoi.wear.mcuservice.aw` (Essential Mode LCD & tilt backlight), `com.mobvoi.wear.system.aw`, `com.mobvoi.companion.aw`, and `com.mobvoi.wear.refsysui`.
- **🚀 ~325–440 MB RAM Freed**: Safely disables 18 Mobvoi/telemetry/factory-stub bloat packages by default (`--keep-maps` and `--keep-tts` included), plus opt-in flags (`--disable-wallet`, `--disable-calendar`, `--disable-keep`) for ~117 MB extra RAM if you don't use tap-to-pay, Calendar, or Keep on your wrist.
- **🔋 Display, Cache & AOT Speed Tuning**: Configures FSTN second-screen tilt (`--keep-tilt-to-wake` preserves AMOLED tilt-to-wake), `0.5x` animations, background Wi-Fi/BLE scan suppression, `pm trim-caches 999G`, and `speed-profile` pre-compilation for Google Fit and System UI.
- **⚡ Auto-Discovery for Dynamic Wireless Debugging Ports (`30000–49999`)**: Scans and connects to Wear OS 3.5's rotating Wireless Debugging port in ~2 seconds and locks port `5555` for the session.
- **🔘 Bottom-Right Button Long-Press Remapper (`fit-button-helper/`)**: Tiny 12 KB open-source helper app (`KEYCODE_STEM_PRIMARY = 264`) that maps a 400ms long-press of the bottom-right hardware button to launch **Google Fit Workout** (`RealtimeLauncherActivity`).

---

## 🚀 Quick Start

### 1. Enable Wireless Debugging on the Watch
1. On your TicWatch, open **Settings → System → About** and tap **Build number** 7 times.
2. Go back to **Settings → Developer options** and enable **ADB debugging** and **Wireless debugging**.
3. Pair once with your computer (`adb pair <watch-ip>:<pair-port> <pair-code>`).

### 2. Run the Optimizer (Automatically Backs Up Baseline First)

**macOS / Linux / Windows (Python 3):**
```bash
python3 scripts/optimize_ticwatch.py --watch-ip 192.168.1.50
# Optional flags:
python3 scripts/optimize_ticwatch.py --watch-ip 192.168.1.50 --keep-maps --keep-tts --keep-tilt-to-wake
python3 scripts/optimize_ticwatch.py --watch-ip 192.168.1.50 --disable-wallet --disable-calendar --disable-keep
```

**Windows (PowerShell):**
```powershell
.\scripts\optimize-ticwatch.ps1 -WatchIp "192.168.1.50"
# Optional flags:
.\scripts\optimize-ticwatch.ps1 -WatchIp "192.168.1.50" -KeepTiltToWake -DisableWallet -DisableCalendar -DisableKeep
```

### 3. One-Click Restore to Factory Baseline (Anytime)

**macOS / Linux / Windows (Python 3):**
```bash
python3 scripts/restore_baseline.py --watch-ip 192.168.1.50
```

**Windows (PowerShell):**
```powershell
.\scripts\restore-baseline.ps1 -WatchIp "192.168.1.50"
```

---

## 📦 Protected vs. Disabled Packages

### Protected Packages (Never Disabled)
| Package | Purpose |
| :--- | :--- |
| `com.mobvoi.wear.mcuservice.aw` | **Dual-layer FSTN LCD ("Essential Mode")** & tilt backlight controller |
| `com.mobvoi.wear.system.aw` | Core Mobvoi hardware/system bridge |
| `com.mobvoi.companion.aw` | Bluetooth notification & call bridge to phone |
| `com.mobvoi.wear.refsysui` | Wear OS 3.5 System UI & Launcher |
| `com.google.android.apps.fitness` | Google Fit |

### Disabled Bloatware Packages (`pm disable-user --user 0`)
| Package | Description |
| :--- | :--- |
| `com.mobvoi.wear.health.aw` | TicHealth background daemon |
| `com.mobvoi.wear.fitness.aw` | TicExercise background daemon |
| `com.mobvoi.care` | TicCare promo app |
| `com.mobvoi.wear.privacy.aw` | Mobvoi telemetry uploader |
| `com.mobvoi.wear.account.aw` | Mobvoi cloud account sync |
| `com.mobvoi.wear.appsservice` | Mobvoi app promos service |
| `com.mobvoi.mwf.magicfaces` | TimeShow watch face store bloat |
| `com.mobvoi.wear.watchface.p5` | Heavy built-in Mobvoi watch faces |
| `com.hc.psyService` | Factory hardware test daemon |
| `com.google.android.apps.wearable.retailattractloop` | Retail store demo loop |
| `com.google.android.marvin.talkback` | TalkBack screen reader |
| `com.google.android.tts` | Google Text-to-Speech (~70 MB RAM; keep with `--keep-tts`) |
| `com.google.android.apps.maps` | Google Maps background service (~46 MB RAM; keep with `--keep-maps`) |
| `android.autoinstalls.config.mobvoi.rover` | Mobvoi Play Auto-Install partner stub |
| `com.android.providers.userdictionary` | Unused keyboard user dictionary provider |
| `com.android.managedprovisioning` | Enterprise MDM work-profile provisioning wizard |
| `com.android.wallpaperbackup` | Phone wallpaper cloud backup stub |
| `com.google.android.wearable.setupwizard` | First-time out-of-box pairing wizard |

### Optional Opt-In Packages (`--disable-wallet`, `--disable-calendar`, `--disable-keep`)
| Package | Description |
| :--- | :--- |
| `com.google.android.apps.walletnfcrel` | Google Wallet (~29 MB RAM; `--disable-wallet`) |
| `com.android.nfc` / `com.google.android.clockwork.nfc` | NFC daemon & placement helper (~31 MB RAM; `--disable-wallet`) |
| `com.google.android.calendar` / `com.android.providers.calendar` | Google Calendar & sync provider (~57 MB RAM; `--disable-calendar`) |
| `com.google.android.keep` | Google Keep notes (`--disable-keep`) |

---

## 📄 License

Released under the [MIT License](LICENSE).
