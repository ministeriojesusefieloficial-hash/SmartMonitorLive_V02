@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
 echo Instale Python 3.11 ou 3.12 em https://www.python.org/downloads/windows/
 pause
 exit /b 1
)
py -3 -m venv .venv
if errorlevel 1 goto erro
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 goto erro
echo Instalacao concluida. Abra Iniciar.bat.
pause
exit /b 0
:erro
echo Falha na instalacao.
pause
exit /b 1
