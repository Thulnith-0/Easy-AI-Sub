@echo off
echo Building Headless Python Backend...
if not exist "venv" (
    echo Virtual environment not found. Please run run.bat first to setup the environment.
    pause
    exit /b
)
call venv\Scripts\activate.bat

echo Installing PyInstaller...
pip install pyinstaller

echo Running PyInstaller...
pyinstaller --noconfirm --onedir --console ^
  --add-data "bin/ffmpeg.exe;bin" ^
  --add-data "venv/Lib/site-packages/faster_whisper/assets;faster_whisper/assets" ^
  --hidden-import psutil ^
  --hidden-import pynvml ^
  --hidden-import ctranslate2 ^
  server.py -n "server"

echo Backend Build complete! Check the dist/server folder.
