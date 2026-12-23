@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m snaptv mcp %*
) else (
    py -3 -c "import sys" >nul 2>&1 && (
        py -3 -m snaptv mcp %*
    ) || (
        python -m snaptv mcp %*
    )
)
