@echo off
REM Double-click to start LocalFlow silently (no console window).
REM Uses the project's virtual env if present, else system pythonw.
set "PYW=%~dp0.venv\Scripts\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw.exe"
start "" "%PYW%" "%~dp0launcher.pyw"
