import subprocess
from pathlib import Path
from .config import FFMPEG_EXE

def extract_audio(video_path: Path | str, output_wav: Path | str) -> Path:
    """
    Extracts 16kHz mono audio from a video file using FFmpeg.
    Whisper natively operates on 16kHz 16-bit mono audio.
    """
    video_path = Path(video_path)
    output_wav = Path(output_wav)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    
    cmd = [
        FFMPEG_EXE,
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(output_wav)
    ]
    
    process = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False
    )
    
    if process.returncode != 0:
        raise RuntimeError(f"FFmpeg audio extraction failed: {process.stderr}")
        
    return output_wav

