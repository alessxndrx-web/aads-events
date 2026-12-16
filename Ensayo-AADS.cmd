@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=.;..\.deps;..\.extra;..\security"
python scripts/ensayo_personal.py
pause
