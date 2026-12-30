@echo off
cd /d "%~dp0"
start "" cmd /c "timeout /t 20 >nul & start http://127.0.0.1:8000"
venv\Scripts\python -m uvicorn app:app
pause