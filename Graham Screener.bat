@echo off
rem Double-click to start the Graham Screener dashboard (Windows).
rem Close this window, or press Ctrl+C, to stop it.
cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
  echo uv isn't installed. Install it from https://docs.astral.sh/uv/ and double-click this file again.
  pause
  exit /b 1
)

uv run python -m src.web --open
echo.
echo The dashboard has stopped.
pause
