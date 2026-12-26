@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Execute Instalar.bat primeiro.
 pause
 exit /b 1
)
set SD_ENABLE_ASIO=1
.venv\Scripts\python.exe server.py
if errorlevel 1 pause
