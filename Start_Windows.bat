@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ready
py -3.12 -m venv .venv || py -3.11 -m venv .venv || py -3.14 -m venv .venv || python -m venv .venv || goto fail
:ready
set "PY=.venv\Scripts\python.exe"
if not exist ".venv\installed" (
 "%PY%" -m pip install -r requirements.txt || goto fail
 echo done>.venv\installed
)
"%PY%" setup.py || goto fail
"%PY%" -m streamlit run app.py --server.address localhost --browser.gatherUsageStats false
pause
exit /b
:fail
echo Setup failed. Check internet and Python 3.12 installation. See README.md.
pause
