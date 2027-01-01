@echo off
cd /d "%~dp0"
py -3 ebaz_explorer.py
if errorlevel 1 pause
