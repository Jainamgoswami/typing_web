@echo off
setlocal
echo ==========================================
echo TYPEFLOW - Windows Setup
echo ==========================================

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Please install Python 3.12+ from https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist ".venv" (
  echo Creating virtual environment...
  python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

if not exist ".env" (
  copy .env.example .env >nul
  echo Created .env from .env.example. Please set a strong SECRET_KEY in .env.
)

echo Initializing database...
flask --app run.py init-db

echo Seeding passages, lessons, and achievements...
python seed_data.py

echo.
echo Setup complete.
echo To create an administrator account, run:
echo   flask --app run.py create-admin
echo Then start the server with run_windows.bat
echo.
pause
