---
name: android-adb-tuning
description: >-
  Evidence-driven, non-root Android phone performance diagnosis, safe ADB tuning,
  surgical storage cleanup, tiered bloatware control, camera blur triage, and
  optional read-only malware/trojan audit across OEMs (vivo/OriginOS, Xiaomi/HyperOS,
  OPPO/ColorOS, Samsung/OneUI, Pixel). Use when the user asks to speed up or debug
  a laggy/stuttering Android phone, set up/optimize a new Android phone via ADB,
  clean junk cache safely, debloat/freeze system apps, troubleshoot blurry photos,
  or check an Android device for trojans/malware without root.
---

# Android ADB 性能调优与安全巡检（免 Root）

通用、可逆、证据驱动的安卓手机免 Root 调试与优化 SOP。**跨厂商、跨宿主机 OS（Windows/macOS/Linux）、跨 Agent 复用**。

## 绝对安全红线

1. **宿主机优先**：若当前电脑疑似中毒，**必须先清理/隔离电脑**，再授权手机「USB 调试」。
2. **先只读后写入**：未获用户明确确认前，严禁删除文件、修改 `settings`、停用/卸载包或 `pm clear`。
3. **先窥探再 `rm -rf`**：清理 `Android/data/<pkg>` 前必须先列出含隐藏目录（`.[!.]*`）的子目录体积，仅删确认的纯缓存/日志/废包，**绝不删** `Download/Documents/Movies/Audio/Video` 及照片/聊天记录；清理回收站仅删确认废文件，保留 `.db`/配置元数据；删除可重建索引（如全局搜索 `.vector`）须明示夜间插电可能重建。
4. **`uid=1000` 禁区**：执行停用/卸载前必须核查 `appId` 与 `sharedUser`。**严禁**停用/卸载 `appId=1000`（`android.uid.system`）包（如系统日志、厂商底层 AI/权限/安全/桌面/账号框架）。
5. **依赖与默认角色前置校验**：停用前必查默认浏览器/助手及已装关联包（**高频坑**：Android 版 **Gemini** `com.google.android.apps.bard` 底层依赖 Google App `com.google.android.googlequicksearchbox`，停用后者会直接导致 Gemini 不可用；部分后台进程与其他包共享 UID，属于同一包的子进程而非独立包）。
6. **尊重厂商权限边界**：优先用非破坏性的 `pm disable-user --user 0`。若遇 `SecurityException` 拦截，如实汇报并改提供温和限后台（待机桶 + `RUN_ANY_IN_BACKGROUND ignore`）或系统原生设置开关；仅在用户明确确认后再尝试 UAD-ng 标准的 `pm uninstall -k --user 0`（并区分 `SYSTEM` 包与非 `SYSTEM` 包的还原方式）。
7. **全可逆与收尾**：每次改动后必须**实测回读验收**并给出**精确一键回滚命令**；结束时提醒用户在「开发者选项」**关闭 USB 调试 + 撤销 USB 调试授权**。

## 跨平台 & Shell 防坑铁律

- **禁止在 PowerShell 5.1 里用 `adb shell "..."` 拼接 `$()`、`|` 或嵌套双引号**（会被本地 Shell 提前展开或吃掉引号导致语法错误）。复杂命令一律通过 Python `subprocess.run([adb, "shell", ...])` 执行，并加 `flush=True` / `python -u`。
- **Android `toybox` 限制**：不支持 `sort -h`（改用 `du -sk`/`du -sm` + `sort -nr`），不支持 `find -ls`；`du -sm` 按单文件向上取整到整 MiB，累加和通常会比 `df` 实际释放增量略大几 MiB。
- **Android 11–16 包路径正则**：`pm list packages -3 -f -i -U` 路径含 Base64 `==`（如 `~~xxx==/pkg-yyy==/base.apk=pkg`），必须锚定 `\.apk=([^\s]+)`，禁贪婪 `(.+?)=`。
- **隐藏目录盲区**：`*` 不匹配 `.` 开头目录，排查体积务必带 `.[!.]*`（`du -sm dir/.[!.]* dir/*`）。

---

## 标准 4 阶段流水线

### Phase 0 — 接入就绪
1. 若用户只看到 `此电脑\<手机>\内部存储设备`（MTP 模式），说明 MTP 仅暴露 `/sdcard` 无法做系统调试/排查，引导开启「开发者选项 → USB 调试」并点弹窗**允许**（无需勾选始终允许）。
2. 检查 `adb` 是否可用（脚本会自动探测 `PATH`、WinGet 与常见 SDK 路径）。若缺失，征得同意后安装官方 `platform-tools`（Windows：`winget install --id Google.PlatformTools -e`；macOS：`brew install android-platform-tools`）。
3. 确认 `adb devices` 输出为 `device`（非 `unauthorized`）。

### Phase 1 — 全只读诊断（先拿证据再开药）
运行诊断脚本（输出完整遥测、待机/内存/Swap/存储、DexOpt 分布、可回收缓存、系统开关与候选精简包的 `appId`/`sharedUser`/默认角色）：

```bash
python -u ./scripts/android_diag.py
```

**按 80/20 法则重点看 5 个指标**：
- **虚拟内存 / 内存融合（最常见卡顿元凶，切勿单凭 `SwapTotal` 误判）**：非 Root 下 `/proc/swaps` 通常报 `Permission denied`，且多数厂商即使关闭闪存扩展也会配置 `ZRAM ≈ 1.0× RAM`。**仅凭 `SwapTotal` 和已用量无法单判内存扩展是否开启**——必须结合各厂商属性（如小米 `persist.miui.extm.enable`）、内核写回线程 CPU 飙高（如 vivo `[zhpd]`）、高 `load average` 与磁盘高占用综合判断，并引导用户在手机设置中肉眼核实。确认开启且物理 RAM `≥12 GB` 时，**关闭并重启**通常是收益第一项。
- **存储红线**：`/data` 占用 `>85%` 会触发 UFS SLC 缓外写入与 F2FS GC 写放大，导致大 App 冷启动同步 I/O 假死；目标压到 **`<75%`（留 ≥25% 空闲）**。对比 `df` 总已用与 `/sdcard` 总和，定界大头是相册/下载还是 `/data/data` 应用私有数据（微信/抖音等）。
- **温控与常驻大户**：区分过热降频 vs 内存挤压/I/O 阻塞；列出 Top RAM 常驻的厂商组件、AI 助手与无代理时空转重连的 GMS/Play 进程。
- **ART 编译状态**：检查高频 App 与第三方 App 中停留在 `verify` / `run-from-apk` 的比例。
- **系统开关 & 垃圾缓存**：`window/transition/animator_duration_scale`、`cached_apps_freezer`、`wifi_scan_always_enabled`、`ble_scan_always_enabled`、`screen_off_timeout`，以及 `Download/**/*.apk*`、回收站、`Android/data` 大缓存。

### Phase 2 — 高收益零风险调优（需用户确认）
**A. 手机端手动（收益最高，占 ~80%）**
- 物理内存 `≥12 GB` 时关闭 **内存融合 / 内存扩展 / RAM Plus** 并重启（各厂商路径见 [oem-and-tools.md](./references/oem-and-tools.md)）。
- 清理微信/抖音等私有数据缓存，把总存储压到 `75%` 以下。

**B. ADB 通用参数（全可逆）**
```bash
settings put global window_animation_scale 0.5
settings put global transition_animation_scale 0.5
settings put global animator_duration_scale 0.5
settings put global cached_apps_freezer enabled
settings put global wifi_scan_always_enabled 0
settings put global ble_scan_always_enabled 0
```
*（注：若用户使用室内高精度定位/蓝牙防丢器，保留对应 scan 开关为 `1`。）*

**C. 精准缓存清理**
- 先用 `ls -lh` / `du -sm ... .[!.]*` 逐项展示待删文件与体积，获确认后再删。
- 清理完成后执行 `sm fstrim` 回收空闲闪存块。

**D. 定向 ART 编译（避免盲目全量）**
- **中小型高频延迟敏感 App**（如相机、支付宝、常用支付/工具）：可用 `-m speed -f` 全编译（约 15–180s）。
- **超大型巨无霸 App**（如抖音、微信、淘宝，尤其剩余空间 `<20%` 时）：**优先用 `-m speed-profile -f`**（约 10–80s，按热路径编译且省空间）。**避免**对抖音/微信跑 `-m speed -f`（易耗时 5–7 分钟、吃 1GB+ 临时空间/内存并被 `artd` 中止）。
- **跳过调试版应用**：批量编译前先排除带 `DEBUGGABLE` 标记的开发/调试包（`android_diag.py` 会列出），避免破坏开发者调试运行态。
- **Android 14–16 ART 预期行为与单包回读**：**无近期 `.prof` 运行档案的低频 App 或刚更新完尚未合并 `.prof` 的高频 App**（可查 `lastUpdateTime` 区分），执行 `speed-profile -f` 返回 `Success` 后仍会保持 `verify` / `run-from-apk`，属正常省空间行为，**切勿误报已升级**；单包回读优先用更轻快的 `pm art dump <pkg>`。若用户点名想强提某个包，再单独评估 `-m speed -f`。

### Phase 3 — 分级停用与后台压制（需用户确认）
将候选包按风险分为 3 档呈现（附实测 RSS、功能影响、关联依赖）：
- **🟢 档一（安全，独立 UID）**：如反馈、调研、预装浏览器（确认默认浏览器非它）、游戏商店（非游戏魔盒）、自带邮箱、负一屏、预装短视频/小游戏等。
- **🟡 档二（有明确功能取舍）**：如全局搜索（停用会失去下拉搜 App/部分设置搜索）、厂商 AI 助手、Google App（确认是否用 Gemini / 圈选即搜）。
- **🔴 档三（`appId=1000` 系统核心）**：明确列出**不建议动**。

**执行顺序**：
1. 优先 `pm disable-user --user 0 <pkg>`（不删 APK、不删数据）。
2. 对被厂商 `SecurityException` 拦截的包，提供**温和限后台**方案：
   ```bash
   am set-standby-bucket --user 0 <pkg> restricted
   cmd appops set --user 0 <pkg> RUN_ANY_IN_BACKGROUND ignore
   ```
   （并提示用户在系统原生设置里关闭对应开关，如桌面负一屏；未来升大版本 OTA 前建议先恢复已停用的厂商包。）

### Phase 4 — 验收、回滚与收尾
1. 实测回读所有变更：`settings get`、`df -h`、`pm art dump <pkg>`（或 `dumpsys package dexopt`）、`pm list packages --user 0 -d`、`ps` 残留检查、`am get-standby-bucket`、`cmd appops get`。如需量化冷启动改善，可在优化前后各跑 `am start-activity -W` 对比 `TotalTime`；**未实测耗时则如实说明，切勿声称已量化提速**。
2. 输出**调优前后对比表** + **精确一键回滚命令**（仅含实际生效项）：
   ```bash
   # 还原系统开关
   adb shell "settings put global window_animation_scale 1.0; settings put global transition_animation_scale 1.0; settings put global animator_duration_scale 1.0; settings put global cached_apps_freezer device_default; settings put global wifi_scan_always_enabled 1; settings put global ble_scan_always_enabled 1"
   # 还原已停用包
   adb shell "for p in <pkg1> <pkg2>; do pm enable \$p; done"
   # 还原已限后台包
   adb shell "for p in <pkg1> <pkg2>; do cmd appops set --user 0 \$p RUN_ANY_IN_BACKGROUND allow; am set-standby-bucket --user 0 \$p active; done"
   ```
3. 提醒用户关闭 **USB 调试** + **撤销 USB 调试授权**，按需执行 `adb kill-server`。

---

## 可选子模块（按需触发）

- **木马 / 恶意应用只读巡检**：用户怀疑手机中木马或有异常外连时，运行 `python -u ./scripts/android_security.py`。覆盖 Verified Boot/BL/Root、用户 CA 证书、无障碍/设备管理器/通知监听、AppOps 高危权限、真无图标第三方应用、侧载清单、`/data/local/tmp`、活跃 TCP 映射、多用户盲区提示（如隐私空间无权限读取需用户自查），并提取重点 APK（如 Telegram/WhatsApp/侧载包）v2/v3 签名证书 SHA-256 与官方指纹比对。
- **厂商路径、GitHub 高 Star 工具与拍照变糊定界**：见 [references/oem-and-tools.md](./references/oem-and-tools.md)。
