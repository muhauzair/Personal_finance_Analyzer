@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto driver
where py >nul 2>&1
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3 -m venv .venv
)
if errorlevel 1 goto error
:driver
".venv\Scripts\python.exe" -c "import psycopg" >nul 2>&1
if not errorlevel 1 goto start
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
:start
".venv\Scripts\python.exe" app.py
goto done
:error
echo Setup failed. Check Python 3.11 or 3.12 and your internet connection.
:done
pause
