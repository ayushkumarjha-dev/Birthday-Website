@echo off
setlocal enabledelayedexpansion
title Reusable Celebration Template
cd /d "%~dp0"

echo ========================================================
echo    🌸 Starting Reusable Celebration Template... 🌸
echo ========================================================
echo.

:: 1. Check if Node.js is installed
where node >nul 2>nul
if %errorlevel% equ 0 (
    echo [INFO] Node.js detected.
    if not exist "node_modules\" (
        echo [INFO] First-time setup: installing dependencies...
        call npm install
    )
    echo [INFO] Starting secure Node.js server...
    echo [INFO] Opening http://localhost:3000 in your default browser...
    start "" http://localhost:3000
    node server.js
    goto :done
)

:: 2. Check if Python is installed
where python >nul 2>nul
if %errorlevel% equ 0 (
    echo [INFO] Python detected. Starting local HTTP server on port 3000...
    echo [INFO] Opening http://localhost:3000 in your default browser...
    start "" http://localhost:3000
    python -m http.server 3000
    goto :done
)

where py >nul 2>nul
if %errorlevel% equ 0 (
    echo [INFO] Python launcher detected. Starting local HTTP server on port 3000...
    echo [INFO] Opening http://localhost:3000 in your default browser...
    start "" http://localhost:3000
    py -m http.server 3000
    goto :done
)

:: 3. Fallback: Open index.html directly
echo [WARN] Neither Node.js nor Python was found on this system.
echo [INFO] Opening index.html directly in your default browser...
start "" "index.html"

:done
echo.
echo Server stopped.
pause
