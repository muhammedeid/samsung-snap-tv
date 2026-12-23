@echo off
setlocal EnableExtensions
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"

if exist ".venv\Scripts\python.exe" goto :use_venv
py -3 -c "print('OK')" 2>nul | findstr /x "OK" >nul
if "%ERRORLEVEL%"=="0" goto :use_py
python -m snaptv mcp %*
exit /b %ERRORLEVEL%

:use_venv
".venv\Scripts\python.exe" -m snaptv mcp %*
exit /b %ERRORLEVEL%

:use_py
py -3 -m snaptv mcp %*
exit /b %ERRORLEVEL%
