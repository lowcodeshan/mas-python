@echo off
echo Setting up BuySheets Database Schema...
echo.

REM Create database if it doesn't exist
echo Creating database...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 -e "CREATE DATABASE IF NOT EXISTS buysheets;"

REM Create SIBS reference table
echo Creating SIBS reference table...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets < database_schema\01_sibs_reference_table.sql

REM Create brands table
echo Creating brands table...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets -e "CREATE TABLE IF NOT EXISTS brands (brand_id INT PRIMARY KEY AUTO_INCREMENT, brand_code VARCHAR(10) UNIQUE NOT NULL, brand_name VARCHAR(100) NOT NULL);"

REM Insert sample brands
echo Inserting sample brands...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets -e "INSERT INTO brands (brand_code, brand_name) VALUES ('LULU', 'Lululemon'), ('NIKE', 'Nike'), ('HAD', 'Haddad'), ('LAC', 'Lacoste'), ('VSI', 'VSI'), ('CK', 'Calvin Klein') ON DUPLICATE KEY UPDATE brand_name = VALUES(brand_name);"

REM Create mapping system extensions
echo Creating mapping system extensions...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u admin -padmin123 buysheets < database_schema\05_mapping_system_extensions.sql

echo.
echo Database setup complete!
echo.
pause
