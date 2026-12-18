@echo off
cd /d "%~dp0"
python tools\offline.py
if errorlevel 1 (
    pause
    exit /b 1
)
start "" "outputs\Astra.html"
