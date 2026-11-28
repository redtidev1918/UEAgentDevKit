@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -X utf8 ueagent.py hygiene menu %*
set "status=%errorlevel%"
popd
exit /b %status%
