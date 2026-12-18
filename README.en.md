# android-adb-tuning

[简体中文](./README.md) | **English**

> **Evidence-driven, non-root Android phone ADB performance diagnosis, tuning, surgical cleanup, and read-only security audit Agent Skill**  
> Portable across AI coding agents (Antigravity, Claude Code, Codex, Cursor) and desktop OSes (Windows / macOS / Linux).

---

## Key Features

- **Diagnose First, Tune Safely, 100% Reversible**: Starts strictly read-only to gather real telemetry (storage fullness, swap/RAM-expansion writeback, thermal state, top CPU/RAM, ART DexOpt status, reclaimable caches, default roles, and `appId`/`sharedUser`). Every write requires explicit user confirmation and outputs exact one-line rollback commands.
- **Zero-Dependency Cross-Platform Scripts**: Ships with two pure Python standard-library scripts that auto-discover `adb` (from `PATH`, WinGet, or standard Android SDK paths, with `ADB_PATH` override). No `pip install` needed — usable standalone without any AI agent.
- **Battle-Tested Guardrails Built In**: Avoids Windows PowerShell 5.1 quoting/piping bugs, Android `toybox` limitations (no `sort -h` / `find -ls`), Android 11–16 package-path Base64 `==` regex pitfalls, hidden dot-directory blind spots (`.vector`, `.web_video_cache_*`), bloated `-m speed` compilation timeouts on mega-apps, and disabling Google App when Gemini is installed.
- **Optional Read-Only Security & Trojan Audit**: Checks Verified Boot / bootloader lock / `su`, user-installed CA certificates, accessibility services, device admins, notification listeners, dangerous AppOps, true launcher-less third-party apps, sideloads, active TCP connections mapped to UID, and extracts APK Signature Scheme v2/v3 X.509 certificate SHA-256 fingerprints.

---

## Compatibility & Device Support

### 1. Android Devices & OS Versions

| Status | Device / ROM | Notes & Caveats |
|---|---|---|
| ✅ **Fully Field-Verified** | **iQOO Neo7 SE** (OriginOS / Android 16, Dimensity 8200, Antigravity) | End-to-end verified: read-only diagnostics, before/after disabling RAM expansion, system tuning knobs, targeted ART compilation, surgical hidden-cache cleanup, tiered `pm disable-user` with OEM `SecurityException` fallback (standby bucket + `RUN_ANY_IN_BACKGROUND ignore`), and APK v2/v3 cert verification |
| 🟡 **Partially Field-Verified** | **Xiaomi 13 Ultra** (HyperOS 3 / Android 16, 16 GB RAM, Codex) | Verified cross-agent import on **Codex**, full read-only `android_diag.py` run (165 3rd-party apps DexOpt breakdown), leftover APK cleanup & verification in `Download/WeiXin`, and `pm art dump` readback; **not yet tested**: modifying `settings`, disabling preinstalled apps, `appops`, security audit, or camera triage |
| 🟡 **Theoretically Compatible (Untested)** | **vivo / iQOO** (OriginOS / Funtouch OS) | Closest match to the verified baseline; OriginOS strictly guards `pm disable-user` on several preinstalled packages, handled automatically via the fallback path |
| 🟡 **Theoretically Compatible (Untested)** | **Other Xiaomi / Redmi** (HyperOS / MIUI) | Enable **USB debugging (Security settings)** in Developer Options before modifying `settings` or `appops`; verify RAM extension via `persist.miui.extm.enable` and Settings UI (do not infer from `SwapTotal` alone) |
| 🟡 **Theoretically Compatible (Untested)** | **OPPO / OnePlus / realme** (ColorOS / OxygenOS) | Enable **Disable permission monitoring** in Developer Options for full `appops` control; rely on live script output for package names |
| 🟡 **Theoretically Compatible (Untested)** | **Samsung** (One UI) | RAM expansion is called **RAM Plus**; preinstalled packages use `com.samsung.*` / `com.sec.*` |
| 🟡 **Theoretically Compatible (Untested)** | **Google Pixel / Stock AOSP / Honor MagicOS** | Standard AOSP commands apply; Honor MagicOS remains AOSP-based (`com.hihonor.*`) |
| ⚠️ **Android Version** | **Android 11 – 16** recommended | `cached_apps_freezer` requires Android 11+; `cmd role` and `artd/dexopt` behaviors require Android 10+; Android 9 and below have partial support |

> **Transparency Note**: **iQOO Neo7 SE (OriginOS / Android 16, Antigravity)** is verified end-to-end; **Xiaomi 13 Ultra (HyperOS 3 / Android 16, Codex)** is partially verified (read-only diagnostics, leftover APK cleanup, and `pm art dump` readback — also confirming drop-in portability on **Codex**). Concrete package examples in `references/oem-and-tools.md` focus on OriginOS. For other OEMs, always inspect the live `appId`/`sharedUser` output and cross-check with [UAD-ng](https://github.com/Universal-Debloater-Alliance/universal-android-debloater-next-generation). **PRs and Issues with test reports on additional devices are welcome!**

### 2. HarmonyOS Support

| HarmonyOS Variant | Support | Details |
|---|---|---|
| **HarmonyOS 2.0 / 3.0 / 4.0 / 4.2** (AOSP dual-framework) | 🟡 **Partial (Untested)** | Retains an AOSP compatibility layer with USB debugging and `adb shell`. Basic read-only diagnostics (storage/RAM/processes/APK cert/`/sdcard` scan) and common `settings` knobs generally work. Differences: ① packages use `com.huawei.*` / `com.ohos.*`; ② no manual RAM-expansion toggle (managed automatically); ③ aggressive OEM blocking on disabling/uninstalling preinstalled apps — do not touch Huawei Account, distributed services, or core AI packages |
| **HarmonyOS NEXT (HarmonyOS 5.0+)** | ❌ **Not Supported** | Removes AOSP and ART entirely in favor of ArkTS / ArkCompiler / HAP packages and **`hdc` (HarmonyOS Device Connector)**. None of the commands this skill relies on (`adb`, `pm`, `am`, `dumpsys`, `cmd appops`, `dexopt`, `settings`, APK signing blocks) exist there. A separate toolchain using DevEco Studio / `hdc` + `hidumper` + `bm` + `aa` is required |
| **Android compatibility containers on HarmonyOS** (e.g., ZhuoYiTong / DroiTong, EasyAbroad) | ❌ **Not Supported** | Sandboxed inside a container; host-side ADB cannot inspect or tune OS-level scheduling, RAM expansion, or ART outside the container |

### 3. Host Requirements

- **OS**: Windows 10/11, macOS, Linux
- **Python**: **3.9+** (standard library only, zero external dependencies)
- **ADB (Google Platform-Tools)**: Auto-detected; if missing:
  - Windows: `winget install --id Google.PlatformTools -e`
  - macOS: `brew install android-platform-tools`
  - Linux: `sudo apt install android-tools-adb` (or your distro's package manager)
  - Custom binary path: set `ADB_PATH=/path/to/adb`
- **Phone**: Enable **Developer Options → USB debugging** and accept the RSA prompt (plain MTP file-transfer mode only exposes `/sdcard` and cannot inspect or tune the OS).

---

## Repository Layout & Standalone Script Usage

```text
android-adb-tuning/
├── SKILL.md                      # Main skill instructions: safety redlines, pitfalls & 4-phase SOP
├── README.md                     # Documentation (Simplified Chinese)
├── README.en.md                  # Documentation (English)
├── LICENSE                       # MIT License
├── scripts/
│   ├── android_diag.py           # Read-only performance, storage, DexOpt, cache & role diagnostics
│   └── android_security.py       # Read-only security/trojan audit & APK v2/v3 cert SHA-256 verifier
└── references/
    └── oem-and-tools.md          # OEM RAM-expansion paths, high-star OSS tools & camera blur triage
```

### Run Scripts Standalone (No AI Agent Required)

```bash
# 1. Read-only performance, storage, DexOpt & knob diagnostics
python -u scripts/android_diag.py

# 2. Read-only security / trojan audit (makes zero changes)
python -u scripts/android_security.py

# 3. Security audit + verify installed Telegram / WhatsApp v2/v3 cert SHA-256
python -u scripts/android_security.py --verify-certs

# 4. Pull and verify custom packages (temporary APKs are deleted immediately)
python -u scripts/android_security.py --verify-certs org.telegram.messenger com.example.app
```

> **Multi-User / Privacy Space Blind Spot**: Isolated secondary profiles (such as vivo Privacy Space `User 666`) cannot be enumerated by non-root `adb shell` due to Android permission boundaries. Inspect apps inside such spaces manually on the device.

---

## Installation (as an AI Agent Skill)

Follows the standard Agent Skills layout (`SKILL.md` at repository root), compatible with **Antigravity, Claude Code, Codex, and Cursor**:

### Option 1: Git Clone (Recommended)

```bash
git clone https://github.com/FLLxiaopi/android-adb-tuning.git ~/.agents/skills/android-adb-tuning
```

> Antigravity users may alternatively clone to `~/.gemini/config/skills/android-adb-tuning` (pick one to avoid duplicates).

### Option 2: Agent Skills CLI (`npx skills`)

```bash
npx skills add FLLxiaopi/android-adb-tuning
```

### Option 3: Download ZIP

1. Download the pre-packaged `android-adb-tuning-skill.zip` from [Releases](https://github.com/FLLxiaopi/android-adb-tuning/releases) (or GitHub **Code → Download ZIP** and rename the extracted folder to `android-adb-tuning`).
2. Place the `android-adb-tuning` folder under `~/.agents/skills/`.

### Example Prompts

Start a new session, plug in your phone with USB debugging enabled, and ask:
- *"Use `android-adb-tuning` to diagnose and optimize this Android phone."*
- *"Use `android-adb-tuning` to run a read-only security/malware check on this phone."*
- *"My phone photos are blurry — triage whether it's hardware or software using `android-adb-tuning`."*

---

## 4-Phase Workflow Summary

1. **Phase 0 — Connect**: Verify authorized ADB (`device`) state and ensure the host PC itself is clean.
2. **Phase 1 — Read-Only Diagnosis**: Identify 80/20 bottlenecks (flash-backed RAM expansion thrashing, `>85%` F2FS/UFS GC cliff, thermal throttling, resident RAM hogs, DexOpt distribution, always-on background scans, and hidden cache folders).
3. **Phase 2 — High-ROI Safe Tuning (Confirmation Required)**: Disable RAM expansion on `≥12 GB` RAM devices, free storage below `75%`, set animation scales to `0.5`, enable `cached_apps_freezer`, disable always-on Wi-Fi/BLE scans, clean verified caches + `sm fstrim`, and run targeted ART compilation (`-m speed -f` for small/medium latency-sensitive apps; `-m speed-profile -f` for mega-apps like Douyin/WeChat/Taobao).
4. **Phase 3 & 4 — Tiered Control & Verification (Confirmation Required)**: Present candidates in 3 tiers (🟢 Safe / 🟡 Trade-off / 🔴 `uid=1000` DO NOT TOUCH), apply `pm disable-user` (falling back to `restricted` standby bucket + `RUN_ANY_IN_BACKGROUND ignore` when OEM-blocked), read back every changed value, print exact rollback commands, and remind the user to disable USB debugging and revoke authorizations.

---

## Safety Redlines & Disclaimer

- If your host PC is suspected of malware, **clean or isolate the PC first** before authorizing USB debugging.
- **Never** disable or uninstall core system packages sharing `appId=1000` (`android.uid.system`).
- If **Gemini** (`com.google.android.apps.bard`) is installed, **do not** permanently disable Google App (`com.google.android.googlequicksearchbox`) — Gemini depends on it.
- Before installing a major OS (OTA) upgrade, re-enable any disabled OEM packages via `pm enable`.
- Provided "as is" under the MIT License using only documented Android ADB interfaces and read-only commands. Always back up important data before modifying your device.

---

## Recommended Companion Open-Source Tools

See [references/oem-and-tools.md](./references/oem-and-tools.md): [Shizuku](https://github.com/RikkaApps/Shizuku), [UAD-ng](https://github.com/Universal-Debloater-Alliance/universal-android-debloater-next-generation), [App Manager](https://github.com/MuntashirAkon/AppManager), [Canta](https://github.com/samolego/Canta), [SD Maid 2/SE](https://github.com/d4rken-org/sdmaid-se), [Hail](https://github.com/aistra0528/Hail).

## License

[MIT](./LICENSE) © 2026 FLLxiaopi
