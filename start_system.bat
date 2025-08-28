@echo off
echo ========================================
echo AI-Powered Buy Sheet Mapping System
echo ========================================
echo.

echo Starting the system...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if required packages are installed
echo Checking required packages...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install required packages
        pause
        exit /b 1
    )
)

REM Check database connection
echo Testing database connection...
python -c "from database import db_manager; print('Database connection successful')" 2>nul
if errorlevel 1 (
    echo ERROR: Database connection failed
    echo Please ensure MySQL is running and database is accessible
    echo Check config.py for database settings
    pause
    exit /b 1
)

echo.
echo Starting FastAPI server...
echo.
echo The system will be available at: http://localhost:8000
echo.
echo Press Ctrl+C to stop the server
echo.

REM Start the FastAPI server
python main.py

pause
