# OEM 差异、高 Star 开源工具与拍照变糊定界参考

## 1. 各大厂商「内存融合 / 虚拟内存」关闭路径

| 厂商 / 系统 | 关闭路径（物理内存 ≥12 GB 推荐关闭后重启） | 典型写回线程 / 备注 |
|---|---|---|
| **vivo / iQOO（OriginOS）** | `设置 → 运存与存储空间 → 内存融合` | `[zhpd]`；OriginOS 对 `pm disable-user` 拦截较严，被拦包改用待机桶 + `RUN_ANY_IN_BACKGROUND ignore` |
| **小米 / Redmi（HyperOS / MIUI）** | `设置 → 更多设置 → 内存扩展` | 可参考 `persist.miui.extm.enable`（注意 `SwapTotal` 含 ZRAM，勿单判）；修改 `settings`/`appops` 需同开「USB 调试（安全设置）」。*HyperOS 3 / Android 16 已完成只读诊断与废包清理部分实测* |
| **OPPO / 一加 / 真我（ColorOS）** | `设置 → 关于本机 → 运行内存 → 内存拓展` | 开发者选项需同步开「禁止权限监控」以完整执行 `appops` |
| **三星（One UI）** | `设置 → 设备维护 → 内存 → RAM Plus` | 可直接关闭或降为最低 |
| **华为 / 荣耀** | 多为系统自动调度（部分机型无手动开关） | 重点优化存储空间 `<75%` 与「应用启动管理」 |

## 2. GitHub 高 Star 免 Root 开源工具清单

| 项目 | 仓库 | 定位 |
|---|---|---|
| **Shizuku** | `RikkaApps/Shizuku` | 无线调试免 Root 授权底座，让下方工具脱离电脑运行 |
| **UAD-ng** | `Universal-Debloater-Alliance/universal-android-debloater-next-generation` | 电脑端精简预装（`Recommended/Advanced/Expert/Unsafe` 分级，含各 OEM 列表） |
| **App Manager** | `MuntashirAkon/AppManager` | 极客全能管理（组件/Tracker/AppOps/DexOpt） |
| **Canta** | `samolego/Canta` | 手机端版 UAD-ng（配 Shizuku） |
| **SD Maid 2/SE** | `d4rken-org/sdmaid-se` | 深度清理残留目录、僵尸缓存与垃圾 |
| **Hail（雹）** | `aistra0528/Hail` | 冻结不常用国产毒瘤与断网空转的 GMS/Google App（配 Shizuku，点图标秒解冻） |

> 避坑：避免运行修改 `dalvik.vm.*` 堆参数或“一行极限优化”的野鸡脚本，在 Android 14–16 上常为负优化。

## 3. 常见厂商包精简经验（以 OriginOS 为例）

- **常驻且值得优先处理**：负一屏 `com.vivo.hiboard`（同时在 `设置 → 桌面设置 → 智慧桌面` 关闭开关解除桌面绑定）、自带浏览器 `com.vivo.browser`（常在 `files/.web_video_cache_*` 囤积数百 MB–GB 缓存）、游戏中心 `com.vivo.game`（非 `gamecube`/`gamespace`，不影响游戏性能）、预装短视频/小游戏。
- **有功能取舍**：全局搜索 `com.vivo.globalsearch`（`com.vivo.dis` 为其同 UID 子进程，停用可省 ~250–350 MB 并阻止 `.vector` 数 GB 索引重建，但会失去桌面下拉搜索与部分设置页搜索）；`com.google.android.googlequicksearchbox`（**若装有 Gemini `com.google.android.apps.bard` 则勿永久停用**，改用 Hail 按需冻结）。
- **切勿触碰（`appId=1000`）**：`com.android.bbklog`（需关日志走拨号盘 `*#*#112#*#*` 或开发者选项）、`com.vivo.ai.gptagent`、`com.vivo.aiengine`、`com.vivo.permissionmanager`、`com.vivo.secure`、`com.bbk.launcher2`、厂商账号框架。

## 4. 拍照变糊 / 不清晰 30 秒定界法（硬件 vs 软件）

1. **镜片与镜头膜**：强光斜视检查划痕/油膜/起雾；有镜头膜撕掉并用酒精棉片擦净。
2. **OIS 光学防抖 / VCM 对焦马达测试**：对着 **15 cm 文字** 与 **3 m 外物体** 来回点按对焦。若近清远糊、远清近糊、反复拉风箱合不上焦，或轻晃机身镜头处有异常松动哒哒声（摔落/电动车摩托支架震动高发），基本为 **OIS/VCM 物理损坏**，软件无法修复，需售后换模组。
3. **软硬件 A/B 对照**：同光线拍同一远景，对比 **原厂相机（专业模式）** vs **微信拍照 / Open Camera**。仅原厂糊 → 相机算法配置/缓存异常，可 `pm clear <camera_pkg>` 重置（不删相册照片）；两边同样糊 → 100% 镜头玻璃或模组硬件问题。
