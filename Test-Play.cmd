@echo off
setlocal
if exist "%~dp0ueagent.py" (
  uv run --project "%~dp0." --extra media python "%~dp0ueagent.py" uap-lab --video %*
) else (
  "%~dp0ueagent.exe" uap-lab --video %*
)
set "result=%errorlevel%"
if "%~1"=="" pause
exit /b %result%
