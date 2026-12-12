@echo off
if not exist .venv\Scripts\activate.bat (
  echo Create the environment first: python -m venv .venv
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
uvicorn agent.api:app --reload
