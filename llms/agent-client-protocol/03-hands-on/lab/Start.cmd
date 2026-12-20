@echo off
setlocal
cd /d "%~dp0"
set "PATH=%CD%\.bootstrap\Scripts;%USERPROFILE%\.local\bin;%PATH%"
where uv >nul 2>&1 && goto launch
echo Installing uv in this lab folder...
py -3 -m venv .bootstrap || python -m venv .bootstrap || goto failed
.bootstrap\Scripts\python.exe -m pip install uv || goto failed
:launch
uv run --locked bridge.py %*
if not errorlevel 1 exit /b 0
:failed
echo Install uv from https://docs.astral.sh/uv/getting-started/installation/ and retry.
pause
exit /b 1
