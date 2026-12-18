# android-adb-tuning

**简体中文** | [English](./README.en.md)

> **免 Root、证据驱动的安卓手机 ADB 性能诊断、调优与安全巡检 Agent Skill**  
> *Evidence-driven, non-root Android phone performance diagnosis, safe ADB tuning, surgical cache cleanup, camera blur triage, and optional read-only malware audit skill — portable across AI coding agents (Antigravity, Claude Code, Codex, Cursor) and OSes (Windows / macOS / Linux).*

---

## 核心特性

- **先诊断、后调优、全可逆**：默认只读采集真实遥测数据（存储水位、Swap/内存融合写回、温控、Top CPU/RAM、ART 编译分布、可回收缓存、默认角色与 `appId/sharedUser`），任何写操作均需用户明确确认，并附精确一键回滚命令。
- **零依赖跨平台脚本**：自带两个纯 Python 标准库脚本（自动探测 `PATH` / WinGet / 常见 Android SDK 下的 `adb`，也支持 `ADB_PATH` 环境变量覆盖），无需安装第三方包，脱离 AI Agent 也可直接命令行运行。
- **实战防坑固化**：规避 Windows PowerShell 5.1 引号/管道解析、Android `toybox` 缺少 `sort -h` / `find -ls`、Android 11–16 包路径 Base64 `==` 正则错位、`.` 隐藏缓存目录盲区、巨型 App 盲目 `-m speed` 编译超时爆盘、停用 Google App 导致 Gemini 不可用等真实踩坑。
- **安全与木马快速巡检（可选）**：核查 Verified Boot / Bootloader / Root、用户级 CA 证书、无障碍/设备管理器/通知监听、AppOps 高危权限、真无图标第三方包、侧载清单、活跃 TCP 映射，并支持提取 APK Signature Scheme v2/v3 证书 SHA-256 与官方指纹比对。

---

## 兼容性与机型适配说明

### 1. Android 机型与系统

| 状态 | 机型 / 系统范围 | 说明与注意事项 |
|---|---|---|
| ✅ **已完整实机验证** | **iQOO Neo7 SE**（OriginOS / Android 16，天玑 8200，Antigravity） | 已完整验证只读诊断、关闭内存融合前后对比、系统参数调优、定向 ART 编译、隐藏缓存精准清理、分级停用与厂商拦截降级（待机桶 + `RUN_ANY_IN_BACKGROUND ignore`）、APK v2/v3 签名核验 |
| 🟡 **部分实机验证** | **小米 13 Ultra**（HyperOS 3 / Android 16，16 GB RAM，Codex） | 已验证跨 Agent（Codex）直接导入、`android_diag.py` 全只读诊断（165 个第三方包 DexOpt 分布）、`Download/WeiXin` 残留 APK 清理与核验、`pm art dump` 单包回读；**未测**修改 `settings`/停用预装/`appops`/安全巡检/拍照定界 |
| 🟡 **理论兼容（未实机验证）** | **vivo / iQOO**（OriginOS / Funtouch OS） | 与实测机型同源，预装包参考清单最为直接；OriginOS 对 `pm disable-user` 拦截较严，脚本与 SOP 已内置平滑降级方案 |
| 🟡 **理论兼容（未实机验证）** | **其他小米 / Redmi**（HyperOS / MIUI） | 修改部分 `settings` / `appops` 前需同步开启「开发者选项 → USB 调试（安全设置）」；内存扩展可结合 `persist.miui.extm.enable` 与设置页核实 |
| 🟡 **理论兼容（未实机验证）** | **OPPO / 一加 / 真我**（ColorOS / OxygenOS） | 开发者选项需同步开启「禁止权限监控」以完整执行 `appops`；包名与 OriginOS 不同，需以脚本实测输出为准 |
| 🟡 **理论兼容（未实机验证）** | **三星**（One UI） | 内存扩展对应 `RAM Plus`；预装包名以 `com.samsung.*` / `com.sec.*` 为主 |
| 🟡 **理论兼容（未实机验证）** | **Google Pixel / 类原生 AOSP / 荣耀 MagicOS** | 标准 AOSP 命令通用；荣耀 MagicOS 底层仍基于 AOSP，预装包以 `com.hihonor.*` 为主 |
| ⚠️ **系统版本要求** | 推荐 **Android 11 – 16** | `cached_apps_freezer` 需 Android 11+；`cmd role` 与部分 `artd/dexopt` 行为需 Android 10+；Android 9 及以下仅部分只读与基础参数可用 |

> **诚实说明**：目前已完成端到端实机验证的机型为 **iQOO Neo7 SE（OriginOS / Android 16，Antigravity）**；**小米 13 Ultra（HyperOS 3 / Android 16，Codex）** 已完成只读诊断、残留 APK 清理与 `pm art dump` 部分验证（同时确认 Skill 可无缝移植至 **Codex**）。`references/oem-and-tools.md` 中的包名精简示例以 OriginOS 为主，其他厂商机型执行停用前请务必以诊断脚本采集的真实 `appId/sharedUser` 与 [UAD-ng](https://github.com/Universal-Debloater-Alliance/universal-android-debloater-next-generation) 分级清单为准。**欢迎通过 Issue / PR 提交更多机型的实测反馈！**

### 2. 是否支持鸿蒙系统（HarmonyOS）？

| 鸿蒙版本 / 形态 | 支持状态 | 详细说明 |
|---|---|---|
| **HarmonyOS 2.0 / 3.0 / 4.0 / 4.2**（基于 AOSP 双框架） | 🟡 **部分兼容（未实机验证）** | 底层保留 AOSP 兼容层，支持 USB 调试与 `adb shell`。只读诊断（存储/内存/进程/APK 签名/`/sdcard` 扫描）与基础 `settings` 开关大多可用；但存在差异：① 预装包名为 `com.huawei.*` / `com.ohos.*`；② 无手动「内存融合」关闭开关（由系统自动调度）；③ 华为对预装包停用/卸载拦截极严，切勿盲目禁用华为账号、分布式能力或智慧引擎核心包 |
| **HarmonyOS NEXT（HarmonyOS 5.0+，纯血鸿蒙）** | ❌ **不支持** | 已移除 AOSP 与 ART 运行时，全面转向 ArkTS / ArkCompiler / HAP 包格式与 **`hdc`（HarmonyOS Device Connector）** 调试工具链，不存在本 Skill 依赖的 `adb`、`pm`、`am`、`dumpsys`、`cmd appops`、`dexopt`、`settings` 及 APK 签名块。如需排查请基于 DevEco Studio / `hdc` + `hidumper` + `bm` + `aa` 另行实现 |
| **鸿蒙内安卓兼容容器（如卓易通 / 出境易）** | ❌ **不支持** | 受容器沙箱隔离限制，宿主机侧 ADB 无法接管容器外的系统调度、内存融合或 ART 编译 |

### 3. 宿主机环境与前置依赖

- **操作系统**：Windows 10/11、macOS、Linux
- **Python**：Python **3.9+**（仅使用标准库，零 `pip install` 依赖）
- **ADB（Google Platform-Tools）**：脚本自动探测常见路径，缺失时可安装：
  - Windows：`winget install --id Google.PlatformTools -e`
  - macOS：`brew install android-platform-tools`
  - Linux：`sudo apt install android-tools-adb`（或对应发行版包管理器）
  - 自定义路径：设置环境变量 `ADB_PATH=/path/to/adb`
- **手机端**：需开启「开发者选项 → **USB 调试**」并在弹窗点「允许」（普通 MTP「内部存储设备」模式仅暴露 `/sdcard`，无法执行系统级诊断与调优）。

---

## 仓库结构与工具脚本说明

```text
android-adb-tuning/
├── SKILL.md                      # Skill 主入口：安全红线、防坑铁律与 4 阶段标准 SOP
├── README.md                     # 项目说明（简体中文）
├── README.en.md                  # 项目说明（English）
├── LICENSE                       # MIT 开源协议
├── scripts/
│   ├── android_diag.py           # 只读性能诊断脚本（存储/内存/Swap/温控/CPU/DexOpt/缓存/角色）
│   └── android_security.py       # 只读安全与木马巡检脚本（权限/无障碍/侧载/TCP/APK 签名校验）
└── references/
    └── oem-and-tools.md          # 各厂商内存融合路径、高 Star 开源工具、OriginOS 避坑与拍照定界
```

### 脚本独立运行方式（无需 AI Agent）

```bash
# 1. 全只读性能、存储、DexOpt 与系统状态诊断
python -u scripts/android_diag.py

# 2. 全只读安全 / 木马巡检（仅只读，不修改设备）
python -u scripts/android_security.py

# 3. 安全巡检 + 自动校验已装 Telegram / WhatsApp 的 v2/v3 签名证书 SHA-256
python -u scripts/android_security.py --verify-certs

# 4. 指定额外包名拉取并校验 APK 签名证书（校验完自动删除临时 APK）
python -u scripts/android_security.py --verify-certs org.telegram.messenger com.example.app
```

> **多用户 / 隐私空间盲区提示**：如手机启用了隐私空间（例如 vivo 原子隐私系统 `User 666`），受 Android 权限隔离限制，普通免 Root `adb shell` 无权读取其内部已安装应用列表，需用户切入隐私空间自行核查。

---

## 安装与使用（作为 AI Agent Skill）

本仓库遵循通用 Agent Skills 目录规范（根目录直接包含 `SKILL.md`），兼容 **Antigravity、Claude Code、Codex、Cursor** 等支持 `SKILL.md` 的 Agent：

### 方式一：Git 克隆（推荐，便于后续 `git pull` 更新）

```bash
git clone https://github.com/FLLxiaopi/android-adb-tuning.git ~/.agents/skills/android-adb-tuning
```

> Antigravity 用户也可克隆至 `~/.gemini/config/skills/android-adb-tuning`（二选一即可，避免重复加载）。

### 方式二：Agent Skills CLI（`npx skills`）

```bash
npx skills add FLLxiaopi/android-adb-tuning
```

### 方式三：手动下载 ZIP

1. 前往 [Releases](https://github.com/FLLxiaopi/android-adb-tuning/releases) 下载打包好的 `android-adb-tuning-skill.zip`（或点击本页右上角 **Code → Download ZIP** 并将解压目录重命名为 `android-adb-tuning`）。
2. 确保 `SKILL.md` 位于 `android-adb-tuning/` 下一级根目录，将其移动到 `~/.agents/skills/`（Windows 为 `C:\Users\<你的用户名>\.agents\skills\`）。

### 使用方法

重开一个新对话，将手机开启 USB 调试并连接电脑，直接对 Agent 说：

- **日常卡顿 / 新机优化**：「用 `android-adb-tuning` 帮我排查优化这台手机」
- **安全排查**：「用 `android-adb-tuning` 帮我查下这台手机有没有木马」
- **拍照发虚定界**：「手机拍照不清晰了，帮我结合 `android-adb-tuning` 排查下是硬件还是软件问题」

---

## 4 阶段调优流程概览

1. **Phase 0 — 接入就绪**：确认 ADB 授权（`device` 状态）与宿主机安全。
2. **Phase 1 — 全只读诊断**：定位 80/20 瓶颈（内存融合写回、`>85%` 存储 F2FS/UFS GC 拐点、过热降频、常驻大户、DexOpt 状态、后台扫描开关与隐藏大缓存）。
3. **Phase 2 — 零风险高收益调优（需确认）**：关闭内存融合（`≥12 GB` 物理运存）、压缩存储至 `<75%`、动画缩放 `0.5`、`cached_apps_freezer=enabled`、关闭常驻 Wi-Fi/BLE 扫描、精准清理确认缓存 + `sm fstrim`、定向 ART 编译（中小高频 `-m speed -f`，巨型 App 优先 `-m speed-profile -f`）。
4. **Phase 3 & 4 — 分级停用 / 后台压制 & 验收收尾（需确认）**：按 🟢 安全 / 🟡 取舍 / 🔴 `uid=1000` 禁区展示并执行 `pm disable-user`（遇厂商拦截平滑降级为 `restricted` 待机桶 + `RUN_ANY_IN_BACKGROUND ignore`），实测回读并输出一键回滚命令，提醒关闭 USB 调试与撤销授权。

---

## 安全红线与免责声明

- 若宿主机电脑本身疑似感染木马，**请先清理或隔离电脑**再授权手机 USB 调试。
- **严禁**对共享 `appId=1000`（`android.uid.system`）的系统核心包执行停用或卸载。
- 若手机已安装 **Gemini**（`com.google.android.apps.bard`），请勿永久停用 Google App（`com.google.android.googlequicksearchbox`），否则会导致 Gemini 无法启动。
- 升级系统大版本（OTA）前，建议先使用回滚命令 `pm enable` 恢复已停用的厂商系统包。
- 本项目以 MIT 协议按“现状”提供，仅使用 Android 官方公开 ADB 接口与只读诊断命令；使用前请备份重要数据，作者不对因误操作或厂商 ROM 差异引发的数据丢失或系统异常承担责任。

---

## 推荐搭配的高 Star 开源项目

详见 [references/oem-and-tools.md](./references/oem-and-tools.md)：[Shizuku](https://github.com/RikkaApps/Shizuku)、[UAD-ng](https://github.com/Universal-Debloater-Alliance/universal-android-debloater-next-generation)、[App Manager](https://github.com/MuntashirAkon/AppManager)、[Canta](https://github.com/samolego/Canta)、[SD Maid 2/SE](https://github.com/d4rken-org/sdmaid-se)、[Hail（雹）](https://github.com/aistra0528/Hail)。

## License

[MIT](./LICENSE) © 2026 FLLxiaopi
