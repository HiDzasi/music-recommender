@echo off
echo =============================================
echo Music Recommender ML System
echo =============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.9+
    pause
    exit /b 1
)

echo [1/3] Database initialization...
python init_db.py
if errorlevel 1 (
    echo.
    echo [ERROR] Database init failed
    echo Check settings in src/core/config.py
    pause
    exit /b 1
)

echo.
echo [2/3] Installing dependencies...
pip install -r desktop/requirements.txt -q

echo.
echo [3/3] Starting application...
echo.
python desktop/app.py

if errorlevel 1 (
    echo.
    echo [ERROR] Application crashed
    pause
)
