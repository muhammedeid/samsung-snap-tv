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

REM 1) Find a real Python 3.10+ interpreter (prefer 3.13/3.12/3.11 if multiple exist, avoid MS Store stub)
set "PY_CMD="
for %%C in ("py -3.13" "py -3.12" "py -3.11" "py -3" "python") do (
    if not defined PY_CMD (
        %%~C -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=%%~C"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python 3.10+ was not found on this PC.
    echo Install Python 3.12 or 3.13 from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during setup.
    echo.
    pause
    exit /b 1
)

echo [SnapTV] Using Python:
%PY_CMD% --version
echo.

REM 2) Create virtual environment if missing
if not exist ".venv\Scripts\python.exe" (
    echo [SnapTV] Creating virtual environment (.venv)...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        echo.
        pause
        exit /b 1
    )
)

REM 3) Verify core imports (self-heals empty/broken .venv automatically!)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, wsproto, multipart" >nul 2>&1
if errorlevel 1 (
    echo [SnapTV] Installing core packages...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install --prefer-binary -r requirements-core.txt
    ".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, wsproto, multipart" >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [ERROR] Core dependencies failed to install on this Python version.
        echo If you installed a brand-new Python release ^(e.g. 3.14/3.15^),
        echo install Python 3.12 or 3.13 from https://www.python.org/downloads/
        echo then delete the ".venv" folder and run start.bat again.
        echo.
        pause
        exit /b 1
    )
    echo.
    echo [SnapTV] Installing optional acceleration packages ^(binary wheels only^)...
    for %%P in (websockets qrcode pillow numpy sounddevice) do (
        ".venv\Scripts\python.exe" -m pip install --only-binary=:all: %%P >nul 2>&1 || echo [INFO] Optional package %%P skipped - built-in fallback active.
    )
    echo.
)

set "PYTHONPATH=%~dp0src"
set "SNAPTV_PORT=8765"

echo [SnapTV] Starting server at http://127.0.0.1:%SNAPTV_PORT%
echo [SnapTV] Browser will open automatically once ready.
echo [SnapTV] Keep this window open while using SnapTV ^(Ctrl+C to stop^).
echo.

REM Open Edge/Chrome app window (or default browser) only after server responds
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "$url='http://127.0.0.1:%SNAPTV_PORT%/'; $status=$url+'api/status'; $ok=$false; for($i=0; $i -lt 40; $i++){ try{ Invoke-WebRequest -UseBasicParsing -Uri $status -TimeoutSec 1 | Out-Null; $ok=$true; break } catch { Start-Sleep -Milliseconds 300 } }; if($ok){ $edge=(Get-Command msedge -ErrorAction SilentlyContinue); $edgePath=Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'; $chromePath=Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'; if($edge){ Start-Process msedge -ArgumentList ('--app='+$url) } elseif(Test-Path $edgePath){ Start-Process $edgePath -ArgumentList ('--app='+$url) } elseif(Test-Path $chromePath){ Start-Process $chromePath -ArgumentList ('--app='+$url) } else { Start-Process $url } }"

REM Run server in foreground so any error/traceback stays visible!
".venv\Scripts\python.exe" -m snaptv serve --host 0.0.0.0 --port %SNAPTV_PORT% %*
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] SnapTV exited with error code %EXIT_CODE%.
    echo Copy the error above and share it so we can fix it.
)
echo.
pause
exit /b %EXIT_CODE%
