@echo off
chcp 65001 >nul
cd /d "%~dp0"
python --version
if errorlevel 1 (echo Python is not installed. & pause & exit /b 1)
python app.py
pause
