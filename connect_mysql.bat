@echo off
echo MySQL Connection Helper for BuySheets Project
echo ===========================================
echo.
echo Choose connection option:
echo 1. Connect as admin
echo 2. Connect as vshanmu
echo 3. Connect to buysheets database as admin
echo 4. Connect to buysheets database as vshanmu
echo 5. Exit
echo.
set /p choice="Enter your choice (1-5): "

if "%choice%"=="1" (
    "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123
) else if "%choice%"=="2" (
    "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u vshanmu -ppassword123
) else if "%choice%"=="3" (
    "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets
) else if "%choice%"=="4" (
    "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u vshanmu -ppassword123 buysheets
) else if "%choice%"=="5" (
    echo Goodbye!
    pause
    exit
) else (
    echo Invalid choice. Please run the script again.
    pause
)
