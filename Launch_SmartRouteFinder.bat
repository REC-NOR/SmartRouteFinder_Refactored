
@echo off
setlocal
title Smart Route Finder Launcher

set "PROJECT_DIR=C:\Users\Raeden\Desktop\Py\Database Version Latest\SmartRouteFinder_Refactored"
set "SERVICE=MySQL80"

echo ========================================
echo      SMART ROUTE FINDER LAUNCHER
echo ========================================
echo.

sc query "%SERVICE%" | findstr /I "RUNNING" >nul
if errorlevel 1 (
    echo MySQL Server is not running.
    echo.
    echo Press Win + R, type services.msc,
    echo find MySQL80, and click Start.
    echo.
    pause
    exit /b 1
)

if not exist "%PROJECT_DIR%\main.py" (
    echo Could not find main.py at:
    echo %PROJECT_DIR%
    echo.
    echo Please check the project folder path.
    pause
    exit /b 1
)

cd /d "%PROJECT_DIR%"
set "PYTHONUNBUFFERED=1"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$p = Read-Host 'Enter your route_app MySQL password' -AsSecureString; $env:SMARTROUTE_DB_PASSWORD = [System.Net.NetworkCredential]::new('', $p).Password; & py main.py"

if errorlevel 1 (
    echo.
    echo The application closed with an error.
    pause
)

endlocal
