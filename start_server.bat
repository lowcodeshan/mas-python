@echo off
title AI Buy Sheet Mapping System - Server
echo ========================================
echo AI-Powered Buy Sheet Mapping System
echo ========================================
echo.
echo Starting server on http://localhost:8000
echo.
echo This window will show server logs and errors
echo Keep this window open to monitor the system
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Change to the project directory
cd /d "%~dp0"

REM Start the server with detailed logging
python -c "from main import app; import uvicorn; uvicorn.run(app, host='0.0.0.0', port=8000, log_level='info', access_log=True)"

echo.
echo Server stopped.
pause
