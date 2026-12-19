@echo off
cd /d "%~dp0"
echo Open http://127.0.0.1:5075/ in your browser. Keep this window open.
".venv\Scripts\python.exe" live.py
pause
