#!/usr/bin/env python3
"""Read-only Android security / trojan triage helper via ADB.

Checks: verified boot/BL/su, user CA certs, multi-user profiles (flags blind spots),
accessibility/device admin/notification listeners, proxy/DNS, dangerous AppOps,
true hidden-icon 3rd-party packages, sideloaded packages, active TCP sockets mapped to UID,
/data/local/tmp, and optional APK v2/v3 signing certificate SHA-256 extraction.
"""
import argparse
import hashlib
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from android_diag import find_adb, sh, log

TCP_STATES = {
    "01": "ESTABLISHED", "02": "SYN_SENT", "03": "SYN_RECV",
    "0A": "LISTEN",
}

OFFICIAL_INSTALLERS = {
    "com.android.vending",
    "com.bbk.appstore", "com.vivo.appstore",
    "com.xiaomi.market",
    "com.heytap.market", "com.oppo.market",
    "com.huawei.appmarket", "com.hihonor.appmarket",
    "com.sec.android.app.samsungapps",
}

KNOWN_CERTS = {
    "org.telegram.messenger": "49C1522548EBACD46CE322B6FD47F6092BB745D0F88082145CAF35E14DCC38E1",
    "org.telegram.messenger.web": "49C1522548EBACD46CE322B6FD47F6092BB745D0F88082145CAF35E14DCC38E1",
    "com.whatsapp": "3987D043D10AEFAF5A8710B3671418FE57E0E19B653C9DF82558FEB5FFCE5D44",
}


def parse_proc_net(content: str, is_v6: bool):
    rows = []
    for line in content.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 8 or parts[3] not in TCP_STATES:
            continue
        lip_h, lp_h = parts[1].split(":")
        rip_h, rp_h = parts[2].split(":")
        if is_v6:
            raw_l = b"".join(bytes.fromhex(lip_h[i:i + 8])[::-1] for i in range(0, 32, 8))
            raw_r = b"".join(bytes.fromhex(rip_h[i:i + 8])[::-1] for i in range(0, 32, 8))
            lip = socket.inet_ntop(socket.AF_INET6, raw_l).removeprefix("::ffff:")
            rip = socket.inet_ntop(socket.AF_INET6, raw_r).removeprefix("::ffff:")
        else:
            lip = socket.inet_ntoa(bytes.fromhex(lip_h)[::-1])
            rip = socket.inet_ntoa(bytes.fromhex(rip_h)[::-1])
        rows.append((TCP_STATES[parts[3]], f"{lip}:{int(lp_h, 16)}", f"{rip}:{int(rp_h, 16)}", int(parts[7])))
    return rows


def extract_v2_v3_certs(apk_path: Path):
    data = apk_path.read_bytes()
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0:
        return []
    cd_off = struct.unpack_from("<I", data, eocd + 16)[0]
    if cd_off < 24 or data[cd_off - 16:cd_off] != b"APK Sig Block 42":
        return []
    blk_sz = struct.unpack_from("<Q", data, cd_off - 24)[0]
    pos = cd_off - blk_sz
    end = cd_off - 24
    certs = []
    while pos + 12 <= end:
        plen = struct.unpack_from("<Q", data, pos)[0]
        pid = struct.unpack_from("<I", data, pos + 8)[0]
        val = data[pos + 12:pos + 8 + plen]
        pos += 8 + plen
        if pid in (0x7109871A, 0xF05368C0, 0x1B93AD61) and len(val) >= 4:
            slen_all = struct.unpack_from("<I", val, 0)[0]
            sp = 4
            while sp + 4 <= min(4 + slen_all, len(val)):
                sl = struct.unpack_from("<I", val, sp)[0]
                signer = val[sp + 4:sp + 4 + sl]
                sp += 4 + sl
                if len(signer) < 4:
                    continue
                sdl = struct.unpack_from("<I", signer, 0)[0]
                sd = signer[4:4 + sdl]
                if len(sd) < 4:
                    continue
                dl = struct.unpack_from("<I", sd, 0)[0]
                cp = 4 + dl
                if cp + 4 > len(sd):
                    continue
                cl_all = struct.unpack_from("<I", sd, cp)[0]
                cp += 4
                while cp + 4 <= min(cp + cl_all, len(sd)):
                    cl = struct.unpack_from("<I", sd, cp)[0]
                    certs.append(sd[cp + 4:cp + 4 + cl])
                    cp += 4 + cl
    return certs


def verify_certs(adb: str, pkgs: list[str]):
    log("\n=== 6. APK SIGNING CERTIFICATE SHA-256 ===")
    with tempfile.TemporaryDirectory() as td:
        for pkg in pkgs:
            _, po, _ = sh(adb, f"pm path {pkg}")
            remote = next((l[8:].strip() for l in po.splitlines() if l.strip().endswith("base.apk")), "")
            if not remote:
                continue
            local = Path(td) / f"{pkg}.apk"
            r = subprocess.run([adb, "pull", remote, str(local)], capture_output=True, text=True, timeout=60)
            if r.returncode != 0 or not local.exists():
                log(f"  [{pkg}] pull failed")
                continue
            hashes = sorted({hashlib.sha256(c).hexdigest().upper() for c in extract_v2_v3_certs(local)})
            expected = KNOWN_CERTS.get(pkg)
            if hashes:
                for h in hashes:
                    verdict = ""
                    if expected:
                        verdict = " [MATCHES OFFICIAL]" if h == expected else " [DIFFERS FROM PRIMARY - CHECK KEY ROTATION]"
                    log(f"  [{pkg}] v2/v3={h}{verdict}")
            else:
                kt = shutil.which("keytool")
                if kt:
                    ko = subprocess.run([kt, "-printcert", "-jarfile", str(local)], capture_output=True, text=True, errors="replace").stdout
                    sha = next((l.strip() for l in ko.splitlines() if "SHA256:" in l), "no SHA256")
                    log(f"  [{pkg}] v1={sha}")
            local.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-certs", nargs="*", help="Extra package names to pull and verify v2/v3 cert SHA-256")
    args = ap.parse_args()

    adb = find_adb()
    if not adb:
        log("ERROR: adb not found.")
        sys.exit(2)

    log("=== 1. INTEGRITY & USERS & /data/local/tmp & USER CA ===")
    _, out, _ = sh(
        adb,
        "for p in ro.boot.verifiedbootstate ro.boot.flash.locked ro.debuggable ro.secure service.adb.tcp.port; do "
        "echo \"$p=$(getprop $p)\"; done; "
        "echo '---SU---'; which su 2>/dev/null || echo NO_SU; "
        "echo '---USERS---'; pm list users; "
        "echo '---TMP---'; ls -la /data/local/tmp 2>/dev/null; "
        "echo '---USER_CA---'; ls -la /data/misc/user/0/cacerts-added 2>/dev/null || echo NONE",
    )
    log(out)

    log("\n=== 2. HIGH-RISK PERSISTENCE & HIJACK SETTINGS ===")
    _, priv, _ = sh(
        adb,
        "for k in accessibility_enabled enabled_accessibility_services enabled_notification_listeners "
        "sms_default_application default_input_method; do echo \"secure.$k=$(settings get secure $k)\"; done; "
        "for k in http_proxy private_dns_mode private_dns_specifier; do echo \"global.$k=$(settings get global $k)\"; done; "
        "echo '---DEVICE_ADMINS---'; dumpsys devicepolicymanager | grep -E 'Active admins|Device Owner|Profile Owner|ComponentInfo' | head -n 20",
    )
    log(priv)

    log("\n=== 3. SIDELOADED & NO-LAUNCHER-ICON 3RD-PARTY PACKAGES ===")
    _, raw3, _ = sh(adb, "pm list packages -3 -f -i -U")
    _, raw_all, _ = sh(adb, "pm list packages -U")
    _, raw_l, _ = sh(adb, "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER")

    uid_map = defaultdict(list)
    for l in raw_all.splitlines():
        m = re.match(r"package:(\S+)\s+uid:(\d+)", l.strip())
        if m:
            uid_map[int(m.group(2))].append(m.group(1))

    launchers = {l.strip().split("/")[0] for l in raw_l.splitlines() if "/" in l and "." in l.strip().split("/")[0]}
    pkgs3 = []
    for l in raw3.splitlines():
        s = l.strip()
        if not s.startswith("package:"):
            continue
        m = re.match(r"package:(.+?\.apk)=([^\s]+)\s+installer=([^\s]+)\s+uid:(\d+)", s) or re.match(
            r"package:(.+)=([^\s=]+)\s+installer=([^\s]+)\s+uid:(\d+)", s
        )
        if m:
            pkgs3.append((m.group(2), m.group(3), int(m.group(4))))

    pkg3_set = {p for p, _, _ in pkgs3}
    sideloads = [(p, i, u) for p, i, u in pkgs3 if i not in OFFICIAL_INSTALLERS]
    no_icon = [(p, i, u) for p, i, u in pkgs3 if p not in launchers]
    log(f"Total 3rd-party: {len(pkgs3)} | Sideloaded: {len(sideloads)} | No-launcher-icon: {len(no_icon)}")
    log("--- Sideloaded ---")
    for p, i, u in sorted(sideloads):
        log(f"  {p} | installer={i} | uid={u}{' [NO_ICON]' if p not in launchers else ''}")
    log("--- No-launcher-icon ---")
    for p, i, u in sorted(no_icon):
        log(f"  {p} | installer={i} | uid={u}")

    log("\n=== 4. DANGEROUS APPOPS (3RD-PARTY ALLOWED) ===")
    ops = [
        "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL_PACKAGES", "GET_USAGE_STATS",
        "READ_SMS", "RECEIVE_SMS", "SEND_SMS", "READ_CALL_LOG",
        "MANAGE_EXTERNAL_STORAGE", "PROJECT_MEDIA", "ACTIVATE_VPN",
    ]
    for op in ops:
        _, oo, _ = sh(adb, f"cmd appops query-op --user 0 {op} allow")
        hits = sorted(l.strip() for l in oo.splitlines() if l.strip() in pkg3_set)
        log(f"  {op} ({len(hits)}): {', '.join(hits) if hits else 'NONE'}")

    log("\n=== 5. ACTIVE TCP CONNECTIONS (ESTABLISHED / SYN_SENT / LISTEN) ===")
    _, t4, _ = sh(adb, "cat /proc/net/tcp")
    _, t6, _ = sh(adb, "cat /proc/net/tcp6")
    for st, loc, rem, uid in parse_proc_net(t4, False) + parse_proc_net(t6, True):
        ps = uid_map.get(uid, [f"uid:{uid}"])
        tag = "[3RD]" if any(x in pkg3_set for x in ps) else "[SYS]"
        log(f"  {tag} {st:11s} {loc:22s} -> {rem:22s} | uid={uid} ({','.join(ps[:2])})")

    if args.verify_certs is not None:
        targets = list(args.verify_certs) if args.verify_certs else [p for p in KNOWN_CERTS if p in pkg3_set]
        if targets:
            verify_certs(adb, targets)


if __name__ == "__main__":
    main()
