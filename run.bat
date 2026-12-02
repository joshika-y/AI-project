@echo off
REM Quick start script for Windows
echo Starting AI Documentation Generator...
echo Make sure Ollama is running with Mistral: ollama pull mistral
echo.
cd /d "%~dp0"
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Run: python -m venv venv
    echo Then: venv\Scripts\activate && pip install -r requirements.txt
    pause
    exit /b 1
)
venv\Scripts\uvicorn.exe backend.main:app --reload --host 127.0.0.1 --port 8000
