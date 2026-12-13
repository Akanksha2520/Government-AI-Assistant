@echo off
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
if not exist .venv\Scripts\python.exe (%PY% -m venv .venv)
if not exist .venv\Scripts\python.exe (
  echo Python was not found. Install Python 3.9+ from python.org and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
call .venv\Scripts\activate
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Install failed. Check your internet connection and run start.bat again.
  pause
  exit /b 1
)
python run.py
pause
