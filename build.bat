@echo off
setlocal
title Audio Output Switcher - Builder
cd /d "%~dp0"

echo ================================================
echo   Audio Output Switcher - Build to .exe
echo ================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo Python wasn't found on this PC.
    echo.
    echo Install Python 3.10+ from https://python.org
    echo ^(tick "Add python.exe to PATH" during setup^), then
    echo double-click this file again.
    echo.
    pause
    exit /b 1
)

echo [1/5] Creating a throwaway virtual environment ^(.buildenv^)...
echo        so nothing gets installed into your main Python...
if exist ".buildenv" rmdir /s /q ".buildenv"
python -m venv .buildenv
if errorlevel 1 (
    echo.
    echo Couldn't create a virtual environment - see errors above.
    pause
    exit /b 1
)

set "VENV_PY=.buildenv\Scripts\python.exe"

echo.
echo [2/5] Installing dependencies into the virtual environment...
"%VENV_PY%" -m pip install --upgrade pip >nul
"%VENV_PY%" -m pip install --no-cache-dir -r requirements.txt
if errorlevel 1 (
    echo.
    echo Dependency install failed - see the errors above.
    pause
    exit /b 1
)

echo.
echo [3/5] Installing PyInstaller into the virtual environment...
"%VENV_PY%" -m pip install --no-cache-dir pyinstaller
if errorlevel 1 (
    echo.
    echo PyInstaller install failed - see the errors above.
    pause
    exit /b 1
)

echo.
echo [4/5] Building Jammy.exe ...
"%VENV_PY%" -m PyInstaller --onefile --noconsole --name Jammy --icon="speaker.ico" --add-data "speaker.ico;." --clean main.py
if errorlevel 1 (
    echo.
    echo Build failed - see the errors above.
    pause
    exit /b 1
)

echo.
echo [5/5] Cleaning up - deleting the virtual environment and build
echo        files. Nothing is left installed anywhere but the .exe.
if exist "Jammy.exe" del /f /q "Jammy.exe"
copy /y "dist\Jammy.exe" "Jammy.exe" >nul

rmdir /s /q build >nul 2>nul
rmdir /s /q dist >nul 2>nul
rmdir /s /q .buildenv >nul 2>nul
del /q Jammy.spec >nul 2>nul

echo.
echo ================================================
echo   Done! Jammy.exe is right here in this
echo   folder. Nothing was installed system-wide - the
echo   virtual environment used to build it is already
echo   deleted. Double-click the .exe to run it.
echo ================================================
echo.
pause
