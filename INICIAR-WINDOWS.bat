@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto falha
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto falha
echo Abra http://localhost:5000 no navegador.
.venv\Scripts\python.exe app.py
:falha
pause
