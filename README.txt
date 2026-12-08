# AppCleaner 0.2

AppCleaner is a Windows desktop utility that schedules cleanup of selected open applications. It is designed to close ordinary user apps politely, rather than terminate Windows background services.

## Features

- **Games:** finds common games and applications running from Steam game folders.
- **GPU Saver:** filters visible apps with more than 20% CPU use, or more than 20% per-process NVIDIA GPU activity when the driver supports `nvidia-smi`.
- **Everything:** selects detected visible user applications. It does not mean every Windows process or service.
- **Select your own apps:** choose specific apps from the detected list.
- **Flexible timer:** 30 minutes, 1, 2, 3, 4, 5, 6, 8, 10, 12, or 24 hours, or a custom hours/minutes interval.
- **Warning:** receive a warning before cleanup, change the warning lead time, or turn warnings off. If ignored for 2 minutes, the selected cleanup starts automatically.
- **Windows startup:** optionally launch AppCleaner when you sign in; its cleanup timer starts automatically on that launch.
- **Decline:** declining the warning restarts the full timer.
- **Safer closing:** sends a normal Windows close request first. Optional force-close is off by default.

## Quick start: run from Python

1. Extract the AppCleaner folder.
2. Double-click `install_python.bat`. If Python is already installed, it will tell you. Otherwise, it tries to install Python using Windows Package Manager (`winget`). If winget is unavailable, it opens the official Python downloads page.
3. If you install Python manually, enable **Add python.exe to PATH** in the installer.
4. Open a new Command Prompt in this folder and run:

   ```bat
   py -m pip install psutil
   py appcleaner.py
   ```

You can also run `install_python.bat` whenever you want to check whether Python is installed.

## Build a standalone Windows EXE

1. Double-click `build_exe.bat`.
2. If Python is missing, the script calls `install_python.bat`.
3. The build script installs `psutil` and PyInstaller.
4. When the build finishes, find the executable here:

   `dist\AppCleaner-0.2.exe`

The EXE is built locally on your Windows PC. This source ZIP does not contain a prebuilt EXE. The finished EXE can run on a Windows PC without a separate Python installation.

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer to run from source or build the EXE
- Internet access for first-time Python/package installation
- NVIDIA `nvidia-smi` for supported per-process GPU readings; otherwise GPU values may show `N/A`

## Important safety notes

- AppCleaner only lists processes that own a visible top-level window. Background-only apps and Windows services are not included.
- It excludes itself and a list of critical Windows processes.
- A normal close request gives an application a chance to save work or show its own confirmation dialog.
- If **Force-close apps that ignore the normal close request** is enabled, selected processes still running after the grace period may be terminated. Unsaved work can be lost. Leave this option off unless you understand the risk.
- The CPU/GPU readings and game detection are best-effort. Some launchers, games, anti-cheat software, and GPU drivers may not expose process information in the expected way.
- Save documents and game progress before scheduled cleanup.

## Files

- `appcleaner.py` - the application source code
- `install_python.bat` - checks for Python and attempts installation if it is missing
- `build_exe.bat` - installs build dependencies and creates the standalone EXE
- `requirements.txt` - Python dependency list
- `README.txt` - these instructions
