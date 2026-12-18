#!/usr/bin/env python3
"""Read-only Android performance, storage, DexOpt, and bloat-candidate diagnostics via ADB.

Cross-platform (Windows/macOS/Linux), zero third-party dependencies, no hardcoded user paths.
"""
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path


def find_adb() -> str:
    env_adb = os.environ.get("ADB_PATH")
    if env_adb and Path(env_adb).is_file():
        return env_adb
    found = shutil.which("adb")
    if found:
        return found
    home = Path.home()
    candidates = [
        home / "AppData/Local/Android/Sdk/platform-tools/adb.exe",
        home / "AppData/Local/Microsoft/WinGet/Links/adb.exe",
        home / "Library/Android/sdk/platform-tools/adb",
        home / "Android/Sdk/platform-tools/adb",
        Path("/opt/homebrew/bin/adb"),
        Path("/usr/local/bin/adb"),
        Path("/usr/bin/adb"),
    ]
    for c in candidates:
        if c.is_file():
            return str(c)
    # WinGet Packages fallback (Windows)
    wg = home / "AppData/Local/Microsoft/WinGet/Packages"
    if wg.is_dir():
        for match in wg.glob("Google.PlatformTools_*/platform-tools/adb.exe"):
            if match.is_file():
                return str(match)
    return ""


def sh(adb: str, cmd: str, timeout: int = 35):
    try:
        p = subprocess.run(
            [adb, "shell", cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"


def log(msg: str = ""):
    print(msg, flush=True)


def main():
    adb = find_adb()
    if not adb:
        log("ERROR: adb not found. Install Google Platform-Tools or set ADB_PATH.")
        sys.exit(2)
    log(f"ADB: {adb}")

    dev = subprocess.run([adb, "devices", "-l"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    log("=== 0. ADB DEVICES ===")
    log(dev.stdout.strip())
    if " device " not in dev.stdout and "\tdevice" not in dev.stdout:
        log("ERROR: No authorized device connected. Enable USB debugging and tap Allow.")
        sys.exit(1)

    log("\n=== 1. DEVICE INFO & UPTIME / LOAD ===")
    _, info, _ = sh(
        adb,
        "for p in ro.product.brand ro.product.model ro.build.version.release "
        "ro.build.version.security_patch ro.hardware; do echo \"$p=$(getprop $p)\"; done; uptime",
    )
    log(info)

    log("\n=== 2. STORAGE & MEMORY & SWAP ===")
    _, mem_df, _ = sh(
        adb,
        "df -h /data /storage/emulated 2>/dev/null || df -h; echo '---MEM---'; free -m; "
        "grep -E 'MemTotal|MemAvailable|Cached|SwapTotal|SwapFree|Slab|SUnreclaim' /proc/meminfo; "
        "echo '---OEM RAM EXPANSION HINTS (verify in Settings; SwapTotal includes ZRAM)---'; "
        "getprop | grep -iE 'extm|memfusion|ram_expand|ram_plus|hybridswap|swapfile|zram\\.' | head -n 25; "
        "settings list global | grep -iE 'extm|memfusion|ram_expand|ram_plus' | head -n 10; "
        "settings list system | grep -iE 'extm|memfusion|ram_expand|ram_plus' | head -n 10",
    )
    log(mem_df)

    log("\n=== 3. THERMAL & TOP CPU ===")
    _, therm_cpu, _ = sh(
        adb,
        "dumpsys thermalservice | grep -E 'Current status|mType=0|mType=2|mType=3' | head -n 16; "
        "echo '---TOP CPU---'; top -b -n 1 -s 9 | head -n 16",
    )
    log(therm_cpu)

    log("\n=== 4. TOP 30 RAM PROCESSES (RSS KB) ===")
    _, ram, _ = sh(adb, "ps -A -o RSS,PID,USER,NAME | sort -nr | head -n 30")
    log(ram)

    log("\n=== 5. SYSTEM KNOBS & DEFAULT ROLES ===")
    _, knobs, _ = sh(
        adb,
        "for k in window_animation_scale transition_animation_scale animator_duration_scale "
        "cached_apps_freezer wifi_scan_always_enabled ble_scan_always_enabled "
        "adaptive_battery_management_enabled app_standby_enabled; do "
        "echo \"global.$k=$(settings get global $k)\"; done; "
        "for k in peak_refresh_rate min_refresh_rate screen_off_timeout; do "
        "echo \"system.$k=$(settings get system $k)\"; done; "
        "echo \"role.BROWSER=$(cmd role get-role-holders android.app.role.BROWSER)\"; "
        "echo \"role.ASSISTANT=$(cmd role get-role-holders android.app.role.ASSISTANT)\"",
    )
    log(knobs)

    log("\n=== 6. 3RD-PARTY DEXOPT DISTRIBUTION ===")
    _, pkg3_raw, _ = sh(adb, "pm list packages -3")
    pkg3 = {l.replace("package:", "").strip() for l in pkg3_raw.splitlines() if l.startswith("package:")}
    _, dex_all, _ = sh(adb, "dumpsys package dexopt", timeout=45)
    cur = None
    cnt = Counter()
    unopt = []
    core_pkgs = {
        "com.tencent.mm", "com.eg.android.AlipayGphone", "com.ss.android.ugc.aweme",
        "com.taobao.taobao", "com.xunmeng.pinduoduo", "com.jingdong.app.mall",
        "com.android.camera", "com.sec.android.app.camera", "com.oplus.camera",
        "com.google.android.GoogleCamera",
    }
    core_lines = []
    for line in dex_all.splitlines():
        m = re.match(r"\s+\[([^\]]+)\]\s*$", line)
        if m:
            cur = m.group(1)
            continue
        if cur and "[status=" in line:
            sm = re.search(r"\[status=([^\]]+)\]", line)
            rm = re.search(r"\[reason=([^\]]+)\]", line)
            if sm:
                st = sm.group(1)
                rs = rm.group(1) if rm else ""
                if cur in core_pkgs:
                    core_lines.append(f"  {cur}: status={st} reason={rs}")
                if cur in pkg3:
                    cnt[st] += 1
                    if st not in ("speed", "speed-profile", "everything", "everything-profile"):
                        unopt.append((cur, st))
    log(f"Total 3rd-party packages: {len(pkg3)} | DexOpt: {dict(cnt)}")
    log("Core apps:")
    for cl in sorted(set(core_lines)):
        log(cl)
    if unopt:
        log(f"Unoptimized 3rd-party ({len(set(unopt))}):")
        for p, st in sorted(set(unopt))[:40]:
            log(f"  {p}: {st}")

    log("\n=== 7. SDCARD TOP DIRS & RECLAIMABLE JUNK (MB) ===")
    _, sd, _ = sh(
        adb,
        "echo '--- /sdcard top ---'; du -sm /sdcard/.[!.]* /sdcard/* 2>/dev/null | sort -nr | head -n 15; "
        "echo '--- /sdcard/Android/data top ---'; du -sm /sdcard/Android/data/* 2>/dev/null | sort -nr | head -n 15; "
        "echo -n '--- Download APK leftovers (MB): '; "
        "du -sm /sdcard/Download/*.apk* /sdcard/Download/WeiXin/*.apk* 2>/dev/null | awk '{s+=$1} END {print s+0}'",
        timeout=60,
    )
    log(sd)

    log("\n=== 8. DEBUGGABLE APPS, COMPANION APPS & RECENT ANR ===")
    _, dbg_raw, _ = sh(adb, "dumpsys package packages | grep -E 'Package \\[|DEBUGGABLE'", timeout=45)
    dbg_pkgs = []
    last_pkg = None
    for line in dbg_raw.splitlines():
        pm = re.search(r"Package \[([^\]]+)\]", line)
        if pm:
            last_pkg = pm.group(1)
        elif "DEBUGGABLE" in line and last_pkg in pkg3:
            dbg_pkgs.append(last_pkg)
    log(f"Debuggable 3rd-party apps (skip during batch compile): {sorted(set(dbg_pkgs)) or 'NONE'}")
    _, extra, _ = sh(
        adb,
        "pm list packages | grep -E 'googlequicksearchbox|apps\\.bard|android\\.gms|android\\.vending' | sort; "
        "echo '--- RECENT ANR ---'; dumpsys dropbox | grep -iE 'data_app_anr|system_app_anr|lowmem' | tail -n 10",
    )
    log(extra)


if __name__ == "__main__":
    main()
