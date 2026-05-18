@echo off
echo Starting Easy AI Sub Setup...
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate.bat

echo Installing dependencies...
pip install -r requirements.txt

echo Setting up FFmpeg...
python scripts\download_ffmpeg.py

echo Launching Easy AI Sub...
python main.py
pause
