@echo off
cd /d "%~dp0"
curl.exe -fsS http://127.0.0.1:8786/api/v1/example >nul 2>nul
if not errorlevel 1 (
 start "" http://127.0.0.1:8786/
 exit /b
)
set "labpython=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%labpython%" set "labpython=python"
if exist ".venv\Scripts\python.exe" set "labpython=.venv\Scripts\python.exe"
"%labpython%" -B app.py 8786 --open
if errorlevel 1 pause

