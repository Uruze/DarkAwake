# DarkAwake

[中文](README.md) | **English**

[![Release](https://img.shields.io/github/v/release/Uruze/DarkAwake?style=flat-square&color=38BDF8)](https://github.com/Uruze/DarkAwake/releases/latest)
![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=flat-square)
![License](https://img.shields.io/badge/License-PolyForm--Noncommercial--1.0.0-818CF8?style=flat-square)

A lightweight Windows 10/11 system tray utility that prevents S0 Modern Standby disconnects while automatically turning your screen dark on idle.

<p align="center">
  <img src="./assets/hero-en.svg" alt="How DarkAwake Works" width="100%" />
</p>

## Problem

Remote workflows from a phone are now part of daily life—whether you are running **Gemini / Antigravity, ChatGPT / Codex, Claude Code**, RustDesk, SSH, or long local NAS file transfers from bed.

On most modern Windows 11 laptops, legacy S3 sleep has been removed from firmware in favor of **S0 Modern Standby**. Under S0, letting Windows turn off the display (`Display Off`) immediately drags the machine into Modern Standby, freezing background AI agents and remote sessions offline until you walk back and wake the laptop manually. Disabling display timeout altogether fixes disconnects, but leaves the screen glowing in a dark room.

`DarkAwake` solves both sides cleanly: **it holds a display-and-system execution state lock to prevent S0 freeze, dims hardware backlight to `0` (or applies a pure-black overlay) after idle timeout, and restores your exact previous brightness within 0.1s as soon as you move the mouse or press a key.**

## Features

- **Stops S0 Modern Standby Freezes**: Built-in Win32 `SetThreadExecutionState` keep-awake guard (auto-refreshed periodically), with no need to install PowerToys.
- **True Zero-Backlight Idle Dimming & Instant Wake**:
  - Uses Windows WMI (`WmiMonitorBrightness`) to lower built-in laptop panel backlight to `0`, restoring your exact prior brightness on wake.
  - Automatically falls back to (or combines with) a pure-black topmost overlay for desktops without WMI backlight, multi-monitor setups, or panels that retain faint glow at 0%. Per-Monitor DPI Awareness v2 ensures exact coverage on 125% / 150% / 200% scaling and mixed-DPI displays.
- **Audio-Aware Guard Across All Devices (Small-Window Video Friendly)**:
  - Unlike fullscreen-only dimmers, `DarkAwake` reads Windows native WASAPI audio peaks across **all active output devices** (built-in speakers, wired headphones, and Bluetooth headsets).
  - Watching videos in a small corner window will never trigger idle dimming while audio is playing; a 5-second sustained-audio window filters out brief notification chimes.
- **Portable Single-File Tray App (English / 中文 UI)**:
  - No main window, single-instance lock, persistent config at `%APPDATA%\DarkAwake\config.json`.
  - Click or right-click the tray moon icon to test dimming (2s), pause for 1 hour or indefinitely, change idle timeout (1 / 3 / 5 / 10 / 15 min), toggle audio guard / S0 lock / black overlay / startup, and **switch between English and Chinese on the fly**.
  - Cleanly restores brightness and releases power locks on exit; lid-close hibernate continues to work as configured by Windows.

## Usage

### Prebuilt Binary (Recommended)

Download `DarkAwake.exe` from [Releases](../../releases) and double-click to run. No Python installation is required.

### Run from Source

Requirements: Windows 10 / 11, Python 3.10+.

```bash
git clone https://github.com/Uruze/DarkAwake.git
cd DarkAwake
pip install -r requirements.txt
pythonw dark_awake.py
```

To build a single-file `.exe` locally, run `build.bat`.

## Compatibility & Notes

| Scenario | Behavior |
| :--- | :--- |
| **Laptops supporting true 0% backlight off** | Backlight turns completely off in a dark room while background tasks stay online |
| **Panels with faint 0% glow / External monitors / Desktops** | Desktops and multi-monitor setups automatically enable the pure-black overlay; single-screen faint-glow laptops can enable *Black Overlay Assist* from the tray menu |
| **Watching muted videos** | Without audio or mouse input, the idle timer still dims the screen; use *Pause for 1 Hour* from the tray menu |
| **Recovery if killed while dimmed** | Press your keyboard Brightness Up key (typically `F6` / `Fn+BrightUp`) to restore the display immediately |
| **Antivirus false positives** | The release `.exe` is an unsigned PyInstaller bundle (reproducible via `build.bat`). You can audit the source and run directly via `pythonw` or build locally |

## License

This project is licensed under the **[PolyForm Noncommercial License 1.0.0](LICENSE)** (`PolyForm-Noncommercial-1.0.0`):

- Free to use, modify, and share for personal and noncommercial purposes;
- **Commercial use is strictly prohibited**;
- Redistribution in source or binary form **must retain attribution to `Uruze` and include the license text**.

Copyright © 2026 Uruze
