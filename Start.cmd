@echo off
cd /d "%~dp0"
python setuptrace.py
if errorlevel 1 pause
