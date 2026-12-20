@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python -m rivet.practice
) else (
  py -3 -m rivet.practice
)
if errorlevel 1 (
  echo.
  echo Could not open Rivet. Use a desktop Python 3.10+ with Tk,
  echo or run "py -3 -m rivet --trace shot.json" from this folder.
  pause
)
