@echo off
setlocal
if not exist ".venv\Scripts\activate.bat" (
  echo Virtual environment not found. Please run setup_windows.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
echo Starting TYPEFLOW at http://127.0.0.1:5000
python run.py
pause
