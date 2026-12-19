[casedock-readme.md](https://github.com/user-attachments/files/36599316/casedock-readme.md)
# CASE DOCK

A lightweight, dark-cyan utility launcher for Windows built in Python. Serves as the central hub for the **CaseSuite** utilities—or any local `.exe`, `.pyw`, `.py`, or `.bat` tools you want to keep in one place.

## Features

* **Native UAC Handling:** Launches tools via `os.startfile()` so the dock itself opens instantly without admin prompts, while elevated tools trigger UAC cleanly on demand.
* **Portable JSON Config:** Automatically generates and saves your tool list to `dock_config.json` in the same directory.
* **Auto-Detection:** Pre-populates `CaseCleaner.exe`, `CaseSorter.exe`, and `CaseDash.exe` when placed in the same folder.
* **Quick Management:** Add or remove tools from the UI, relocate missing executables on the fly, pin the dock on top, or jump straight to your suite folder.

## Requirements

* Windows 10 / 11
* Python 3.12+ (Standard Library only)

## Setup

1. Place `CaseDock.exe` in the same folder as your other utilities (e.g., `CaseSuite/`).
2. Run `CaseDock.exe` and pin it to your Windows taskbar.
3. Click **+ Add Tool** anytime to register additional executables or scripts.

## Build Standalone Executable

Requires `pyinstaller` (`py -m pip install pyinstaller`):

```powershell
py -m PyInstaller --onefile --windowed --icon="dock.ico" --add-data "dock.ico;." --name "CaseDock" dock_gui.pyw
```
