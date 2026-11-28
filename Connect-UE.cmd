@echo off
setlocal
if exist "%~dp0ueagent.py" (
  uv run --project "%~dp0." python "%~dp0ueagent.py" connect %*
) else (
  "%~dp0ueagent.exe" connect %*
)
set "result=%errorlevel%"
if "%~1"=="" pause
exit /b %result%
