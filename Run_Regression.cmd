@echo off
echo Close Test Automation first and restore the default DMM, limits and measurement settings in the saved plan.
echo Six file-based scenarios will be verified.
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\RunScenarios.ps1"
if errorlevel 1 echo Regression did not complete or one or more checks failed.
pause
