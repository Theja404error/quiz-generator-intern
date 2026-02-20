@echo off
title BIMBO QUIZ - Setup & Launch
echo ================================================
echo          BIMBO QUIZ - Setup ^& Launch
echo ================================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

echo [1/2] Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
echo.
echo [2/2] Launching BIMBO QUIZ...
echo.
echo ================================================
echo   Opening in your browser shortly...
echo   Press Ctrl+C to stop the server.
echo ================================================
echo.
streamlit run app.py
pause
