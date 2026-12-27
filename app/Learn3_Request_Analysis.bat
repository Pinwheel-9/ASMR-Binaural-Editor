@echo off
chcp 65001 >nul
cd /d "%~dp0"
call "%~dp0Learn_Setup.bat" || (pause & exit /b 1)
"%PY%" "training\pc.py" request <nul
pause
