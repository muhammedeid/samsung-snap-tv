@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

echo ========================================================
echo   SnapTV Studio - Samsung Smart TV Launcher (Windows)
echo ========================================================
echo.

set "PY_CMD="
call :try_py "py -3.13"
if not defined PY_CMD call :try_py "py -3.12"
if not defined PY_CMD call :try_py "py -3.11"
if not defined PY_CMD call :try_py "py -3"
if not defined PY_CMD call :try_py "python"

if not defined PY_CMD goto :no_python

echo [SnapTV] Using Python: %PY_CMD%
%PY_CMD% --version
echo.

if not exist ".venv\Scripts\python.exe" goto :create_venv
goto :check_deps

:create_venv
echo [SnapTV] Creating virtual environment...
%PY_CMD% -m venv .venv
if not exist ".venv\Scripts\python.exe" goto :venv_fail
goto :check_deps

:check_deps
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, wsproto, multipart; print('SNAPTV_DEPS_OK')" 2>nul | findstr /x "SNAPTV_DEPS_OK" >nul
if "%ERRORLEVEL%"=="0" goto :run_server
goto :install_deps

:install_deps
echo [SnapTV] Installing core packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install --prefer-binary -r requirements-core.txt
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, wsproto, multipart; print('SNAPTV_DEPS_OK')" 2>nul | findstr /x "SNAPTV_DEPS_OK" >nul
if not "%ERRORLEVEL%"=="0" goto :deps_fail

echo.
echo [SnapTV] Installing optional binary packages...
call :try_opt websockets
call :try_opt qrcode
call :try_opt pillow
call :try_opt numpy
call :try_opt sounddevice
echo.
goto :run_server

:run_server
set "PYTHONPATH=%~dp0src"
set "SNAPTV_PORT=8765"

echo [SnapTV] Starting server at http://127.0.0.1:%SNAPTV_PORT%
echo [SnapTV] Browser will open automatically once ready.
echo [SnapTV] Keep this window open while using SnapTV. Press Ctrl+C to stop.
echo.

start "" /b powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "%~dp0open_browser.ps1" -Port %SNAPTV_PORT%

".venv\Scripts\python.exe" -m snaptv serve --host 0.0.0.0 --port %SNAPTV_PORT% %*
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" echo.
if not "%EXIT_CODE%"=="0" echo [ERROR] SnapTV exited with error code %EXIT_CODE%.
if not "%EXIT_CODE%"=="0" echo Copy the error above and share it so we can fix it.
echo.
pause
exit /b %EXIT_CODE%

:try_py
%~1 -c "import sys; print('SNAPTV_PY_OK' if sys.version_info[0]==3 and sys.version_info[1]>=10 else 'NO')" 2>nul | findstr /x "SNAPTV_PY_OK" >nul
if "%ERRORLEVEL%"=="0" set "PY_CMD=%~1"
exit /b 0

:try_opt
".venv\Scripts\python.exe" -m pip install --only-binary=:all: %~1 >nul 2>&1
if not "%ERRORLEVEL%"=="0" echo [INFO] Optional package %~1 skipped - built-in fallback active.
exit /b 0

:no_python
echo [ERROR] Python 3.10+ was not found on this PC.
echo Install Python 3.12 or 3.13 from https://www.python.org/downloads/
echo Or run: py install 3.13
echo Make sure to check Add Python to PATH during setup.
echo.
pause
exit /b 1

:venv_fail
echo [ERROR] Failed to create .venv.
echo.
pause
exit /b 1

:deps_fail
echo.
echo [ERROR] Core packages failed to install on this Python version.
echo If you installed a brand-new Python release, try installing Python 3.13:
echo   py install 3.13
echo Then delete the .venv folder and run start.bat again.
echo.
pause
exit /b 1
