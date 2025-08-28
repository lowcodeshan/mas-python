@echo off
echo Fixing database column issues...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets -e "ALTER TABLE mapping_recommendations MODIFY COLUMN recommendation_type VARCHAR(50);"
echo Done!
pause
