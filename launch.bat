@echo off
setlocal
title Local AI Video Clipper

cd /d "%~dp0"

echo ===================================================
echo     Local AI Video Clipper for YouTube Shorts
echo     100%% Free & Offline (Windows 11, 16GB RAM)
echo ===================================================
echo.

set CUDA_VISIBLE_DEVICES=
set ROCR_VISIBLE_DEVICES=
set OLLAMA_LLM_LIBRARY=cpu
set OLLAMA_VULKAN=0

echo [1/2] Starting Ollama in background if not already active...
powershell -Command "Start-Process -FilePath \"$HOME\AppData\Local\Programs\Ollama\ollama.exe\" -ArgumentList 'serve' -WindowStyle Hidden -ErrorAction SilentlyContinue"

echo [2/2] Launching Gradio Web Interface...
echo Open your browser at: http://127.0.0.1:7860
echo.

start "" http://127.0.0.1:7860
".\.venv\Scripts\python.exe" app.py

pause

