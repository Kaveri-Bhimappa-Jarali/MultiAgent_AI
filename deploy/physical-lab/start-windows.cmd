@echo off
cd /d "%~dp0"
py -3 run_lab.py victim %*
if errorlevel 1 pause
