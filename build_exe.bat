@echo off
setlocal EnableExtensions
title Build AppCleaner EXE
cd /d "%~dp0"

echo =====================================
echo          AppCleaner EXE Builder
echo =====================================
echo.

where py >nul 2>nul
if errorlevel 1 (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python is not installed or is not on PATH.
        echo Running the Python setup helper...
        call "%~dp0install_python.bat"
        if errorlevel 1 goto error
    )
)

where py >nul 2>nul
if not errorlevel 1 (
    set "PY=py"
) else (
    set "PY=python"
)

echo Installing required packages...
%PY% -m pip install --upgrade pip
if errorlevel 1 goto error
%PY% -m pip install psutil pyinstaller
if errorlevel 1 goto error

echo.
echo Building AppCleaner.exe...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name AppCleaner-0.2 appcleaner.py
if errorlevel 1 goto error

echo.
echo =====================================
echo Build complete!
echo Your EXE is here:
echo %~dp0dist\AppCleaner.exe
echo =====================================
pause
exit /b 0

:error
echo.
echo Build failed. Read the error messages above.
pause
exit /b 1
