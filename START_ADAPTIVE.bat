@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -c "import PyQt6" >nul 2>&1
if errorlevel 1 (
    echo Python 3.10+ and PyQt6 are required.
    echo Install using: python -m pip install PyQt6
    pause
    exit /b 1
)
"%PYTHON%" adaptive_lab.py %*
if errorlevel 1 (
    echo JARVIS adaptive lab failed to start or returned an error.
    pause
    exit /b 1
)
endlocal
