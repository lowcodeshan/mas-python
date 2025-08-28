@echo off
echo Populating SIBS Fields Table...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets < populate_sibs_fields.sql
echo Done!
pause
