@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 py -3.12 -m venv .venv
 if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt "mcp>=1.9,<2" originpro
if errorlevel 1 goto fail
call start.cmd
exit /b
:fail
echo Check Python 3.12 and Internet access, then try again.
pause
