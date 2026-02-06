@echo off
REM Batch script to install Python dependencies on Windows
echo ========================================
echo Installing Dependencies
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

echo Python found:
python --version
echo.

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip is not available
    echo Trying python -m pip...
    python -m pip --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: pip is not available
        pause
        exit /b 1
    )
    set PIP_CMD=python -m pip
) else (
    set PIP_CMD=pip
)

echo pip found:
%PIP_CMD% --version
echo.

REM Upgrade pip first
echo Upgrading pip...
%PIP_CMD% install --upgrade pip
echo.

REM Install requirements
echo Installing project dependencies...
%PIP_CMD% install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies
    echo Please check the error messages above
    pause
    exit /b 1
)

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Copy .env.example to .env and configure it
echo   2. Run: python main.py --init-db
echo   3. Test: python scripts/test_with_sample_data.py
echo.
pause
