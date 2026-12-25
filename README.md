# CASE DOCK v2.0

A sleek cyber-ops utility launcher for Windows built with Python and Tkinter. Serves as the central hub for the **CASEware** utilities (`CaseCleaner`, `CaseSorter`, `CaseDash`), `netrecon`, and any local `.exe`, `.bat`, `.pyw`, `.py`, or web URL you want one click away.

## What's New in v2.0

* **Neon Cyber-Ops UI (`netrecon` Style):** Windows 10/11 dark DWM titlebar, bracketed mini HUD cards (Suite Tools, Active Now, System Load), category-accented tool cards, search & quick-filter chips (`All`, `CASEware`, `Network`, `External`, `Running`), Always-on-Top pin, and toggleable plain-English hover hints.
* **Live Running-Status Detection:** Automatically highlights currently running tools with a glowing `RUNNING` badge and tracks live CPU/RAM load (when `psutil` is installed).
* **Full Dark Tool Editor:** Add, edit, and reorder (`↑` / `↓`) tools with custom display names, descriptions, categories, CLI arguments, working directories, and per-tool **Run as Administrator (UAC)** elevation.
* **Suite & `netrecon` Auto-Sync:** One-click sync discovers your local CASEware executables/launchers and `netrecon` web dashboard automatically.
* **Portable JSON Config:** Saves your setup cleanly to `dock_config.json` in the suite folder and lets you relocate missing paths on the fly.

## Requirements

* Windows 10 / 11
* Python 3.12+
* Optional: `psutil` (`py -m pip install psutil`) for live running-process badges and mini CPU/RAM readout

## Setup

1. Place `CaseDock.exe` in the same folder as your other utilities (e.g., `CASEware/`).
2. Run `CaseDock.exe` and pin it to your Windows taskbar.
3. Click **+ ADD TOOL** or **SYNC SUITE & NETRECON** anytime to manage your tools.

## Run from Source

Keep `dock_gui.pyw` and `case_theme.py` in the same folder:

```powershell
py dock_gui.pyw
```

## Build Standalone Executable

Requires `pyinstaller` (`py -m pip install pyinstaller`):

```powershell
py -m PyInstaller --onefile --windowed --icon="dock.ico" --add-data "dock.ico;." --hidden-import case_theme --name "CaseDock" dock_gui.pyw
```
