@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

title Skill Generator Launcher
echo ===================================================
echo   Skill Generator - Auto Launcher
echo ===================================================

REM 1. Check/Select Virtual Environment
set "VENV_PATH="
if exist ".venv\Scripts\python.exe" (
    set "VENV_PATH=.venv"
) else (
    if exist "venv\Scripts\python.exe" (
        set "VENV_PATH=venv"
    )
)

if "%VENV_PATH%"=="" (
    echo [INFO] No virtual environment found. Creating one in .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    set "VENV_PATH=.venv"
    echo [INFO] Virtual environment created.
)

echo [INFO] Using virtual environment: %VENV_PATH%
call "%VENV_PATH%\Scripts\activate.bat"

REM 2. Check Dependencies
echo [INFO] Checking dependencies...
python -c "import fastapi, uvicorn, openai, tiktoken" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing/Updating dependencies from requirements.txt...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
) else (
    echo [INFO] Dependencies look existing.
)

REM 3. Check .env
if not exist ".env" (
    if exist ".env.example" (
        echo [WARNING] .env file not found. Creating from .env.example...
        copy .env.example .env >nul
        echo [IMPORTANT] Please edit .env file to add your DeepSeek API Key!
        notepad .env
    ) else (
        echo [WARNING] No .env or .env.example found. You may need to configure API keys manually.
    )
)

echo.
echo [INFO] Starting Application...
echo ===================================================
echo 1. Starting Uvicorn Server in a new window...
start "Skill Generator Backend" cmd /k "call "%VENV_PATH%\Scripts\activate.bat" && uvicorn app.main:app --reload --port 8000"

echo 2. Waiting for server to warm up...
timeout /t 3 /nobreak >nul

echo 3. Opening Web Interface...
start http://localhost:8000

echo ===================================================
echo [SUCCESS] App launched!
echo - Keep the backend window open.
echo - Press any key to close this launcher window.
pause >nul
