@echo off
cd /d "%~dp0"
venv\Scripts\pythonw.exe -m src.serial_sentinel_gui.main # Updated module path
