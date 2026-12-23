@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo [SnapTV Studio] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ is not installed or not in PATH.
    echo Download Python from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [SnapTV Studio] Creating virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv
        pause
        exit /b 1
    )
    echo [SnapTV Studio] Installing dependencies...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [WARN] Some optional packages failed to install. SnapTV will still run with built-in fallbacks.
    )
)

set "PYTHONPATH=%~dp0src"
set "SNAPTV_PORT=8765"

echo [SnapTV Studio] Starting server on http://127.0.0.1:%SNAPTV_PORT% ...
start "SnapTV Server" /min ".venv\Scripts\python.exe" -m snaptv serve --host 0.0.0.0 --port %SNAPTV_PORT% %*

REM Wait briefly for HTTP port to come up
powershell -NoProfile -Command "$i=0; while($i -lt 30){ try{ Invoke-WebRequest -UseBasicParsing http://127.0.0.1:%SNAPTV_PORT%/api/status | Out-Null; break } catch { Start-Sleep -Milliseconds 300; $i++ } }"

REM Open as a sleek standalone app window in Edge or Chrome, fallback to default browser
where msedge >nul 2>&1
if not errorlevel 1 (
    start "" msedge --app="http://127.0.0.1:%SNAPTV_PORT%/"
    goto :done
)
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --app="http://127.0.0.1:%SNAPTV_PORT%/"
    goto :done
)
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" --app="http://127.0.0.1:%SNAPTV_PORT%/"
    goto :done
)
start "" "http://127.0.0.1:%SNAPTV_PORT%/"

:done
echo [SnapTV Studio] Ready! Keep the minimized "SnapTV Server" window open while using SnapTV.
