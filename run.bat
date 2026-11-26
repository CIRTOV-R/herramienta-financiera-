@echo off
REM Lanzador de la Herramienta Financiera (Windows)
cd /d "%~dp0"

if not exist ".venv" (
    echo Creando entorno virtual...
    python -m venv .venv
    .venv\Scripts\pip install --upgrade pip
    .venv\Scripts\pip install -r requirements.txt
)

call .venv\Scripts\activate
python main.py
