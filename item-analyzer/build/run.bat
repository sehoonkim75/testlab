@echo off
cd /d "%~dp0"
if not exist "runtime\pythonw.exe" goto nozip
start "" "runtime\pythonw.exe" -I -B "app\main.py" %1
exit /b
:nozip
echo Please extract the ZIP file first, then run this file again.
pause
