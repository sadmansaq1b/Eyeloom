@echo off
rem Builds dist\Eyeloom\Eyeloom.exe. Needs: pip install pyinstaller -r requirements.txt
cd /d "%~dp0.."
python -m PyInstaller --noconfirm --clean --windowed --name Eyeloom --icon ui\eyeloom.ico ^
  --add-data "ui;ui" --add-data "samples;samples" eyeloom.py
