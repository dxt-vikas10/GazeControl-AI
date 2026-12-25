@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m pip --version >nul 2>&1
  if not errorlevel 1 goto :install
  echo Existing virtual environment has a broken pip. Preserving it as a backup.
  call :backup
  if errorlevel 1 goto :failed
)
if exist ".venv" (
  call :backup
  if errorlevel 1 goto :failed
)
py -3.11 -m venv .venv
if errorlevel 1 goto :failed
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto :failed
exit /b 0
:backup
set "backup=.venv-backup-%RANDOM%-%RANDOM%"
if exist "%backup%" goto :backup
move ".venv" "%backup%" >nul
exit /b %errorlevel%
:failed
echo.
echo Setup failed. Check the error above, Python 3.11 and your internet connection.
pause
exit /b 1
