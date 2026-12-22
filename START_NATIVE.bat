@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not defined JARVIS_NATIVE_DIR set "JARVIS_NATIVE_DIR=%~dp0..\model\general_assistant"
if not exist "%JARVIS_NATIVE_DIR%\native.json" (
  echo Place the model repository beside JARVIS-Ai or set JARVIS_NATIVE_DIR.
  pause
  exit /b 1
)
if not exist ".native-env\Scripts\python.exe" (
  py -3.12 -m venv .native-env
  if errorlevel 1 goto fail
)
set "PY=.native-env\Scripts\python.exe"
fc /b requirements.txt .native-env\installed.txt >nul 2>&1
if errorlevel 1 (
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
  copy /y requirements.txt .native-env\installed.txt >nul
)
"%PY%" main.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or startup failed. Check Python 3.12 and the messages above.
pause
exit /b 1
