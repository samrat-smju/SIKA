@echo off
setlocal
if not exist ".venv\Scripts\python.exe" (
  echo Create the environment first using the README installation steps.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m sika.app
