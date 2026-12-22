@echo off
setlocal EnableExtensions
title Eyeloom - install
cd /d "%~dp0"
set "EL_DIR=%~dp0"
set "EL_DIR=%EL_DIR:~0,-1%"

echo.
echo  Eyeloom - install (no admin needed)
echo  -----------------------------------

set "PY="
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=python"
if not defined PY (
    py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=py -3"
)
if not defined PY (
    echo  Python 3.10 or newer was not found.
    echo  Install it from https://www.python.org/downloads/windows/
    echo  and tick "Add python.exe to PATH", then run install.bat again.
    pause
    exit /b 1
)
for /f "usebackq delims=" %%i in (`%PY% -c "import sys,os; print(os.path.join(os.path.dirname(sys.executable), 'pythonw.exe'))"`) do set "EL_PYW=%%i"
if not exist "%EL_PYW%" (
    echo  Could not find pythonw.exe next to your Python. Reinstall Python from python.org.
    pause
    exit /b 1
)

echo  Installing dependencies...
%PY% -m pip install --user --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    %PY% -m pip install --disable-pip-version-check -q -r requirements.txt
    if errorlevel 1 (
        echo  pip install failed. See the messages above.
        pause
        exit /b 1
    )
)

echo  Creating shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference='Stop'; $q=[char]34; $s=New-Object -ComObject WScript.Shell; $d=$env:EL_DIR;" ^
  "foreach ($p in 'Desktop','Programs') { $a=$s.CreateShortcut((Join-Path ([Environment]::GetFolderPath($p)) 'Eyeloom.lnk'));" ^
  "$a.TargetPath=$env:EL_PYW; $a.Arguments=$q+(Join-Path $d 'eyeloom.py')+$q; $a.WorkingDirectory=$d; $a.IconLocation=(Join-Path $d 'ui\eyeloom.ico'); $a.Description='Eyeloom'; $a.Save() }"
if errorlevel 1 (
    echo  Could not create shortcuts.
    pause
    exit /b 1
)

echo.
echo  Done. Open Eyeloom from your Desktop or the Start menu.
echo.
if /i not "%~1"=="/quiet" (
    start "" "%EL_PYW%" "%EL_DIR%\eyeloom.py"
    pause
)
endlocal
