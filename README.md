# YashEmu — Android Player Launcher

A sleek, BlueStacks-inspired desktop launcher for running Android x86_64 (such as Bliss OS) on Windows with hardware acceleration (`WHPX`) and built-in ADB controls.

## ✨ Features

- **BlueStacks-Inspired Dark UI** — Clean top tab bar, live status indicator (`Running` / `Stopped`), console activity log with Clear button, and a slim right-side vertical toolbar.
- **Hardware Acceleration** — Configured for Windows Hypervisor Platform (`WHPX`) with customizable RAM and CPU core allocation.
- **Integrated ADB Bridge** — One-click ADB connection over port `5556` (`hostfwd=tcp::5556-:5555`) with quick buttons for **Home, Back, Recents, Volume +/-**, and **APK Installation**.
- **ISO & Virtual Disk Management** — Easily browse any Android x86_64 `.iso`, create a 32GB `.qcow2` virtual disk, and boot from ISO or installed disk.
- **Clean Fresh Start & Auto-Save** — Starts in a clean default state for new users and automatically saves local preferences inside `settings.json`.

## 📁 Project Structure

```text
YashEmu/
├── core/
│   ├── __init__.py
│   ├── adb_bridge.py      # ADB connection, key events & APK install wrapper
│   ├── yash_runner.py     # Emulator engine & virtual disk manager
│   └── yashemu.ico        # Custom app icon
├── config.py              # Default config & settings.json persistence
├── main.py                # CustomTkinter BlueStacks-style GUI launcher
├── .gitignore
└── README.md