@echo off
setlocal EnableExtensions
title AppCleaner - Python Setup
cd /d "%~dp0"

echo ==========================================
echo       AppCleaner Python Setup
echo ==========================================
echo.

where py >nul 2>nul
if not errorlevel 1 (
    py --version
    echo Python is already installed.
    goto :done
)

where python >nul 2>nul
if not errorlevel 1 (
    python --version
    echo Python is already installed.
    goto :done
)

echo Python was not found. Trying to install Python using Windows Package Manager...
echo.
where winget >nul 2>nul
if errorlevel 1 goto :manual

winget install --id Python.Python.3.13 --exact --scope user --silent --accept-package-agreements --accept-source-agreements
if errorlevel 1 (
    echo.
    echo The automatic installation did not complete.
    goto :manual
)

echo.
echo Python installation command completed.
echo Close this window and open a NEW Command Prompt if Python is not detected yet.
goto :done

:manual
echo Windows Package Manager (winget) is unavailable or could not install Python.
echo Opening the official Python downloads page instead.
start "" "https://www.python.org/downloads/windows/"
echo.
echo Install Python from python.org and make sure to enable:
echo   Add python.exe to PATH
echo Then run this setup file again.
echo.
pause
exit /b 1

:done
echo.
echo Checking pip...
py -m pip --version >nul 2>nul
if errorlevel 1 (
    python -m pip --version >nul 2>nul
    if errorlevel 1 (
        echo Python was found, but pip is not available yet.
        echo Reinstall Python from https://www.python.org/downloads/windows/
        echo and enable the pip feature.
        pause
        exit /b 1
    )
)
echo.
echo Python setup check finished.
pause
exit /b 0
