@echo off
echo Close Test Automation before running this setup.
echo This copies the project settings to OpenTAP and creates a backup.
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\InstallProject.ps1"
if errorlevel 1 echo Setup did not complete. See the error above.
pause
