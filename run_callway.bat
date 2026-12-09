@echo off
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
    .venv\Scripts\pip.exe install --prefer-binary -r requirements.txt
)
echo Starting CallWay server on http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000/
.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
