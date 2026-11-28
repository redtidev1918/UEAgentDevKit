@echo off
setlocal
python "%~dp0ueagent.py" association --wizard
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
