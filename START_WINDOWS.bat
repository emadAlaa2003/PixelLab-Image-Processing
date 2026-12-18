@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  set "PYTHON=python"
) else (
  set "PYTHON=py -3"
)
%PYTHON% --version
if errorlevel 1 goto error
%PYTHON% -c "import numpy, PIL" >nul 2>nul
if not errorlevel 1 goto run_global
if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -c "import numpy, PIL" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" main.py
pause
exit /b
:run_global
%PYTHON% main.py
pause
exit /b
:error
echo Setup failed. Install Python 3.10+ and retry with internet available for dependency installation.
pause
