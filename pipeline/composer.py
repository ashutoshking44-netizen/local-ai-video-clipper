import os
import subprocess
from pathlib import Path
from typing import Callable
from .config import FFMPEG_EXE

def render_short_clip(
    source_video: Path | str,
    start_time: float,
    end_time: float,
    output_mp4: Path | str,
    voiceover_wav: Path | str | None = None,
    subtitle_ass: Path | str | None = None,
    ducking_volume: float = 0.30,
    voiceover_volume: float = 1.0,
    target_width: int = 1080,
    target_height: int = 1920,
    progress_callback: Callable[[str, float], None] | None = None
) -> Path:
    """
    Renders a vertical 9:16 YouTube Short using FFmpeg with:
    1. Blurred background + centered foreground.
    2. Ducked original audio + synchronized AI voiceover overlay.
    3. Burned-in animated .ass captions.
    4. NVIDIA NVENC hardware acceleration (with automatic CPU fallback).
    """
    source_video = Path(source_video).resolve()
    output_mp4 = Path(output_mp4).resolve()
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    duration = end_time - start_time

    if progress_callback:
        progress_callback("Setting up FFmpeg 9:16 composition filter...", 0.1)

    # Prepare inputs and filtergraph
    inputs = ["-y", "-ss", f"{start_time:.3f}", "-t", f"{duration:.3f}", "-i", str(source_video)]

    has_voiceover = voiceover_wav and Path(voiceover_wav).exists()
    if has_voiceover:
        voiceover_wav = Path(voiceover_wav).resolve()
        inputs.extend(["-i", str(voiceover_wav)])

    # Video filters: blurred background + scaled centered foreground
    v_filters = [
        f"[0:v]scale={target_width}:{target_height}:force_original_aspect_ratio=increase,crop={target_width}:{target_height},boxblur=25:5[bg]",
        f"[0:v]scale={target_width}:-2:force_original_aspect_ratio=decrease[fg]",
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[composed]"
    ]

    last_v = "[composed]"

    # Subtitle burn-in
    work_dir = output_mp4.parent
    if subtitle_ass and Path(subtitle_ass).exists():
        subtitle_ass = Path(subtitle_ass).resolve()
        # Escape path for FFmpeg filter syntax
        clean_sub_path = str(subtitle_ass).replace("\\", "/").replace(":", "\\:")
        v_filters.append(f"{last_v}ass='{clean_sub_path}'[v_out]")
        last_v = "[v_out]"
    else:
        v_filters.append(f"{last_v}null[v_out]")
        last_v = "[v_out]"

    # Audio filters: original audio ducked + voiceover layered
    if has_voiceover:
        a_filter = (
            f"[0:a]volume={ducking_volume:.2f}[orig_a];"
            f"[1:a]volume={voiceover_volume:.2f}[vo_a];"
            f"[orig_a][vo_a]amix=inputs=2:duration=first:dropout_transition=2[a_out]"
        )
    else:
        a_filter = "[0:a]volume=1.0[a_out]"

    filter_complex = ";".join(v_filters) + ";" + a_filter

    # Primary encoder is ultrafast CPU libx264 (universal, reliable)
    encoders_to_try = [
        ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p"],
        ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "22", "-pix_fmt", "yuv420p"]
    ]

    success = False
    last_error = ""

    for enc_flags in encoders_to_try:
        cmd = [
            FFMPEG_EXE,
            *inputs,
            "-filter_complex", filter_complex,
            "-map", last_v,
            "-map", "[a_out]",
            *enc_flags,
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-t", f"{duration:.3f}",
            str(output_mp4)
        ]

        if progress_callback:
            progress_callback(f"Encoding video with {enc_flags[1]}...", 0.5)

        proc = subprocess.run(
            cmd,
            cwd=str(work_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False
        )

        if proc.returncode == 0 and output_mp4.exists() and output_mp4.stat().st_size > 1000:
            success = True
            break
        else:
            last_error = proc.stderr
            print(f"Encoder {enc_flags[1]} failed, attempting fallback...")

    if not success:
        raise RuntimeError(f"FFmpeg failed to compose video: {last_error}")

    if progress_callback:
        progress_callback("Rendering complete!", 1.0)

    return output_mp4

