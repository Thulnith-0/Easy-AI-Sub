# Easy AI Sub

A premium, hardware-accelerated Windows desktop application for generating highly accurate subtitles from video and audio files. Built with a sleek, Apple-style dark mode interface, **Easy AI Sub** leverages local machine learning models via `faster-whisper` to transcribe audio entirely offline, ensuring 100% privacy and uncompromised performance.

## Features
- **Sleek, Modern UI**: Designed with a premium React/Electron frontend featuring smooth animations, dynamic states, and a native Apple-style design system.
- **Hardware Auto-Detection**: The engine intelligently scans your system's VRAM and CPU to automatically select the most optimal AI model and compute type (e.g., CUDA float16 vs CPU int8).
- **Multi-Lingual AI Transcription**: Supports English, Sinhala, and auto-detection using OpenAI's Whisper models.
- **Robust Model Management**: Download, cancel, and delete advanced AI models straight from the UI with real-time ETA and speed tracking.
- **Intelligent Subtitle Cleanup**: Employs an O(n) background cleanup algorithm to automatically strip empty segments and merge micro-gaps for perfectly timed `.srt` files.
- **Offline & Private**: Everything runs locally. No cloud APIs, no subscriptions, no data harvesting.

## Requirements
- **OS**: Windows 10 or 11
- **CPU**: Modern multi-core processor (AMD Ryzen or Intel Core)
- **GPU**: An NVIDIA GPU with CUDA support is *highly recommended* for maximum transcription speed. However, the application will seamlessly and automatically fall back to CPU processing on AMD/Intel systems.

## Installation for Development
If you wish to build or run the source code yourself:

1. Clone the repository.
2. Ensure you have **Python 3.11/3.12** and **Node.js (v18+)** installed.
3. Run `run.bat` in the root directory to build the Python virtual environment and download the required FFmpeg binaries.
4. Navigate into `ui-web/` and run `npm install`.
5. Run `npm run dev` to launch the React frontend, while executing `server.py` using the Python `venv` in a separate terminal.

## Packaging for Production
To package the application into a standalone `.exe` for distribution:
1. Run `npm run build` inside `ui-web/` to compile the React frontend.
2. Run `npm run pack` to bundle the Electron application and the Python backend into `ui-web/dist-electron/win-unpacked`.
