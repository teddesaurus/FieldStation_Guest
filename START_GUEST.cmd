@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    py -3 guest.py
) else (
    python guest.py
)
echo(
echo Guest launcher closed. If it could not start, see README.md.
pause
