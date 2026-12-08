import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"

MODELS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Locate FFmpeg binary reliably
def get_ffmpeg_path() -> str:
    # 1. System PATH
    found = shutil.which("ffmpeg")
    if found:
        return found
    
    # 2. Check WinGet Gyan.FFmpeg installation directory
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        winget_path = Path(local_app_data) / "Microsoft" / "WinGet" / "Packages"
        matches = list(winget_path.glob("**/ffmpeg.exe"))
        if matches:
            return str(matches[0])
            
    # Default fallback
    return "ffmpeg"

def get_ffprobe_path() -> str:
    found = shutil.which("ffprobe")
    if found:
        return found
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        winget_path = Path(local_app_data) / "Microsoft" / "WinGet" / "Packages"
        matches = list(winget_path.glob("**/ffprobe.exe"))
        if matches:
            return str(matches[0])
    return "ffprobe"

FFMPEG_EXE = get_ffmpeg_path()
FFPROBE_EXE = get_ffprobe_path()

# Model configurations
KOKORO_MODEL_PATH = MODELS_DIR / "kokoro-v0_19.onnx"
KOKORO_VOICES_PATH = MODELS_DIR / "voices-v1.0.bin"

# Ensure optimal CPU/GPU environment flags for Ollama on hybrid graphics laptops
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ.setdefault("ROCR_VISIBLE_DEVICES", "")
os.environ.setdefault("OLLAMA_LLM_LIBRARY", "cpu")
os.environ.setdefault("OLLAMA_VULKAN", "0")

OLLAMA_BASE_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
DEFAULT_OLLAMA_MODEL = "llama3.2:3b"

WHISPER_MODEL_SIZE = "base.en"  # "base.en" or "small.en" - fast, accurate, very low VRAM/RAM
