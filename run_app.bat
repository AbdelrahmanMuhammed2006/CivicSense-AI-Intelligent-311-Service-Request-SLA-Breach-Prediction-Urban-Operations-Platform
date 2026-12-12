@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher ^(py^) was not found. Install Python 3.11 or newer and retry.
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 exit /b 1
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

if not exist "data\raw\nyc_311_sample.csv" (
  echo Local sample is missing. Run: .venv\Scripts\python.exe -m civicsense.ingest
  exit /b 1
)
if not exist "models\civicsense_pipeline.joblib" (
  echo Saved model is missing. Run: .venv\Scripts\python.exe -m civicsense.train
  exit /b 1
)

set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
".venv\Scripts\python.exe" -m streamlit run app.py
exit /b %errorlevel%
