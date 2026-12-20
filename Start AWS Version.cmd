@echo off
cd /d "%~dp0backend"
call sam build
if errorlevel 1 (pause & exit /b 1)
cd ..
.venv\Scripts\python run_aws.py
pause
