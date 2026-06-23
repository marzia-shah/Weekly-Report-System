@echo off
echo Weekly Report Management System
echo ================================
echo.

echo Checking Python installation...
python --version
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.7+ and try again
    pause
    exit /b 1
)

echo.
echo Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Starting the application...
echo The application will be available at: http://127.0.0.1:5000
echo Press Ctrl+C to stop the server
echo.
python main.py

pause