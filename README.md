# DarkAwake

**中文** | [English](README_EN.md)

[![Release](https://img.shields.io/github/v/release/Uruze/DarkAwake?style=flat-square&color=38BDF8)](https://github.com/Uruze/DarkAwake/releases/latest)
![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=flat-square)
![License](https://img.shields.io/badge/License-PolyForm--Noncommercial--1.0.0-818CF8?style=flat-square)

轻量级 Windows 10/11 托盘工具：阻止 S0 现代待机息屏断网，同时在闲置时自动零背光熄屏。

<p align="center">
  <img src="./assets/hero-zh.svg" alt="DarkAwake 工作原理" width="100%" />
</p>

## 背景与痛点

现在用手机远程指挥电脑干活已经很常见——无论是 **Gemini / Antigravity、ChatGPT / Codex、Claude Code**，还是 RustDesk、SSH、局域网传 NAS 大文件，躺在床上就能远程发任务。

但多数新款 Windows 11 轻薄本的固件已经移除了传统 S3 睡眠，只保留 **S0 现代待机（Modern Standby）**。在 S0 架构下，系统只要触发自动关屏（`Display Off`），就会同步把整机拉入低功耗待机，后台 Agent 和远控进程随之冻结离线——人不得不重新下床把电脑点亮。而如果直接关闭自动关屏，屏幕常亮在房间里既刺眼又费电。

`DarkAwake` 采用更直接的机制绕过这个限制：**持有系统级显示与唤醒锁以阻断 S0 冻结，闲置达到设定时间后，通过硬件接口将屏幕背光降至 `0`（或覆盖纯黑遮罩）；一旦检测到鼠标或键盘操作，0.1 秒内恢复原亮度。**

## 功能特性

- **阻断 S0 息屏冻结**：内置 Win32 `SetThreadExecutionState` 守护（定期续刷），无需额外安装 PowerToys。
- **闲置零背光暗屏，动鼠即亮**：
  - 笔记本优先调用 WMI `WmiMonitorBrightness` 将硬件背光压至 `0`，恢复时还原至暗屏前的原始亮度。
  - 台式机（无 WMI 背光接口）、外接多显示器，以及 `0%` 仍保留微光的面板，自动或手动启用纯黑全屏遮罩辅助；已启用 Per-Monitor DPI Awareness v2，兼容 125% / 150% / 200% 高分屏缩放与异构多屏。
- **全设备音频防误熄（小屏看视频不黑屏）**：
  - 区别于仅检测“全屏窗口”的同类工具，`DarkAwake` 通过 Windows 原生 WASAPI 动态遍历所有活跃音频输出设备（本机扬声器、3.5mm 有线耳机、蓝牙耳机均支持）。
  - 即使以小窗模式看视频或听网课，只要存在持续音频输出即保持亮屏；内置 5 秒滑动窗口判定，可自动忽略微信等单声短提示音。
- **单文件绿色运行与中英双语托盘**：
  - 无主窗口、单实例互斥、配置保存于 `%APPDATA%\DarkAwake\config.json`。
  - 系统托盘图标支持左/右键菜单：立即熄屏测试（2 秒）、暂停 1 小时 / 无限暂停、调整闲置时长（1 / 3 / 5 / 10 / 15 分钟）、功能开关、**中文 / English 实时切换**、一键开机自启。
  - 退出时自动还原亮度并释放电源锁；不影响系统原有的合盖休眠策略。

## 使用方法

### 直接运行（推荐）

前往 [Releases](../../releases) 下载最新的 `DarkAwake.exe`，双击运行即可在系统托盘看到小月亮图标，无需安装 Python 环境。

### 源码运行

环境要求：Windows 10 / 11，Python 3.10+。

```bash
git clone https://github.com/Uruze/DarkAwake.git
cd DarkAwake
pip install -r requirements.txt
pythonw dark_awake.py
```

如需自行打包单文件 `.exe`，可直接运行仓库内的 `build.bat`。

## 兼容性与说明

| 场景 | 行为说明 |
| :--- | :--- |
| **支持 0 背光熄灭的笔记本**（如联想小新等） | 亮度降至 `0` 后背光完全熄灭，暗室无微光 |
| **0% 仍留微光的面板 / 外接显示器 / 台式机** | 台式机与多屏会自动启用纯黑遮罩；单屏微光机型可在托盘菜单手动勾选「纯黑遮罩辅助」 |
| **静音看长视频** | 无音频输出且无键鼠操作时仍按闲置时长暗屏，可临时在托盘选择「暂停 1 小时」 |
| **进程意外退出时处于暗屏** | 按键盘亮度加键（常见 `F6` / `Fn+亮`）即可立刻恢复亮屏 |
| **安全软件提示** | Releases 中的 `.exe` 由本仓库源码经 PyInstaller 打包且无商业签名，部分杀软可能误报；可自行审计源码并通过 `pythonw` 运行或本地构建 |

## 许可协议

本项目采用 **[PolyForm Noncommercial License 1.0.0](LICENSE)**（`PolyForm-Noncommercial-1.0.0`）许可协议：

- 允许个人与非商业用途免费使用、修改和分发；
- **禁止一切商业用途**；
- 任何形式的分发（源码或二进制文件）**必须保留原作者署名 `Uruze` 及本许可协议**。

Copyright © 2026 Uruze
