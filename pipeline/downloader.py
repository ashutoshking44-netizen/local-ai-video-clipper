import os
import re
from pathlib import Path
from typing import Callable, Optional
import yt_dlp

from .config import FFMPEG_EXE

def is_url(text: str) -> bool:
    """Checks whether text looks like an HTTP/HTTPS URL."""
    if not isinstance(text, str):
        return False
    text = text.strip()
    return bool(re.match(r"^https?://[^\s]+$", text, re.IGNORECASE))

def download_youtube_video(
    url: str,
    output_dir: Path,
    progress_callback: Optional[Callable[[str, float], None]] = None
) -> Path:
    """
    Downloads a video from YouTube (or any yt-dlp supported site) as an MP4 file.
    
    Args:
        url: The video URL.
        output_dir: Directory where the video will be saved.
        progress_callback: Callback receiving (message, progress_float [0.0 - 1.0]).
        
    Returns:
        Path to the downloaded MP4 file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if progress_callback:
        progress_callback("Connecting to YouTube...", 0.01)

    def ytdl_hook(d):
        if not progress_callback:
            return
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0:
                frac = downloaded / total
                speed = d.get("_speed_str", "").strip()
                eta = d.get("_eta_str", "").strip()
                msg = f"Downloading video: {frac*100:.1f}%"
                if speed:
                    msg += f" ({speed}" + (f", ETA {eta}" if eta else "") + ")"
                progress_callback(msg, min(frac * 0.95, 0.95))
        elif status == "finished":
            progress_callback("Merging audio and video streams...", 0.98)

    # Optimize format for fast download and Shorts framing (max 720p is plenty for 9:16 Shorts center crop)
    ydl_opts = {
        "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720]+bestaudio/best[height<=720]/best",
        "merge_output_format": "mp4",
        "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
        "ffmpeg_location": str(Path(FFMPEG_EXE).parent),
        "progress_hooks": [ytdl_hook],
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "postprocessors": [{
            "key": "FFmpegVideoConvertor",
            "preferedformat": "mp4",
        }],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info is None:
                raise RuntimeError("Failed to retrieve video metadata from YouTube.")

            video_id = info.get("id", "downloaded_video")
            # Look for the expected mp4 file in output_dir
            expected_mp4 = output_dir / f"{video_id}.mp4"
            if expected_mp4.exists():
                if progress_callback:
                    progress_callback(f"Downloaded: {info.get('title', video_id)}", 1.0)
                return expected_mp4

            # Fallback search in output_dir
            found_files = list(output_dir.glob(f"{video_id}*"))
            if found_files:
                return found_files[0]

            raise FileNotFoundError(f"Downloaded video file not found in {output_dir}")

    except Exception as e:
        raise RuntimeError(f"YouTube download failed: {str(e)}") from e

