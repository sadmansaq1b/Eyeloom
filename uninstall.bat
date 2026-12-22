@echo off
title Eyeloom - uninstall
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "foreach ($p in 'Desktop','Programs') { $f=Join-Path ([Environment]::GetFolderPath($p)) 'Eyeloom.lnk'; if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f; Write-Host ('  removed ' + $f) } }"
echo.
echo  Shortcuts removed. Your image library was not touched.
echo  You can now delete this folder.
echo.
if /i not "%~1"=="/quiet" pause
