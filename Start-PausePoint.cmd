@echo off
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  set "PY=py -3"
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python 3.10 or newer is required. Install it from python.org, then run this launcher again.
    pause
    exit /b 1
  )
  set "PY=python"
)
%PY% -B -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 10) else 1)"
if errorlevel 1 (
  echo PausePoint needs Python 3.10 or newer. Open https://www.python.org/downloads/ to update it.
  pause
  exit /b 1
)
%PY% -B -m backend.server --open-browser
if errorlevel 1 (
  echo If the address is already in use, close the previous PausePoint window or use the alternate-port command in the README.
  pause
  exit /b 1
)
