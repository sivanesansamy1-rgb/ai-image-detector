@echo off
cd /d "%~dp0"

echo Starting AI Image Detector server...
start "AI Image Detector - Server" cmd /k ".\venv\Scripts\python.exe run.py"

timeout /t 4 /nobreak >nul

echo Starting Ngrok public tunnel...
start "AI Image Detector - Ngrok" cmd /k "ngrok http --domain=magnitude-uniformly-collage.ngrok-free.dev 8000"

echo.
echo Both windows are starting!
echo Public URL (any device): https://magnitude-uniformly-collage.ngrok-free.dev
echo Local URL (this PC):     http://127.0.0.1:8000
echo.
pause
