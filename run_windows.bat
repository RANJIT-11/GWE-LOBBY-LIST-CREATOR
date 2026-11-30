@echo off
cd /d "%~dp0"
if not exist .venv py -m venv .venv
call .venv\Scripts\activate
python -m pip install -r requirements.txt
if "%GWE_ADMIN_PASSWORD%"=="" set GWE_ADMIN_PASSWORD=ChangeMe123!
if "%GWE_SECRET_KEY%"=="" set GWE_SECRET_KEY=change-this-secret-before-deploying
python app.py
pause
