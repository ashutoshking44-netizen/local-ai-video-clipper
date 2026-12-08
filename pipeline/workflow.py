import os
import re
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Callable

from .config import OUTPUT_DIR, TEMP_DIR, DEFAULT_OLLAMA_MODEL, WHISPER_MODEL_SIZE
from .downloader import is_url, download_youtube_video
from .audio import extract_audio
from .transcriber import transcribe_audio
from .curator import curate_highlights_with_ollama
from .tts import synthesize_commentary
from .subtitles import generate_animated_ass
from .composer import render_short_clip

def slugify(value: str) -> str:
    """Converts a title into a filesystem-safe slug."""
    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    return re.sub(r"[-\s]+", "_", value)[:40]

def process_video_workflow(
    video_path: str | Path,
    num_clips: int = 3,
    min_duration: float = 30.0,
    max_duration: float = 60.0,
    voice: str = "af_heart",
    ollama_model: str = DEFAULT_OLLAMA_MODEL,
    whisper_size: str = WHISPER_MODEL_SIZE,
    status_callback: Callable[[str, float], None] | None = None
) -> List[Dict[str, Any]]:
    """
    Complete end-to-end local AI video clipping workflow.
    """
    session_id = f"job_{int(time.time())}"
    job_temp = TEMP_DIR / session_id
    job_temp.mkdir(parents=True, exist_ok=True)
    job_output = OUTPUT_DIR / session_id
    job_output.mkdir(parents=True, exist_ok=True)

    def log(msg: str, progress: float = 0.0):
        print(f"[{session_id}] {msg}")
        if status_callback:
            status_callback(msg, progress)

    # 0. Download if YouTube or Web URL
    video_str = str(video_path).strip()
    if is_url(video_str):
        log(f"Stage 0/5: Fetching video stream from YouTube: {video_str}...", 0.01)
        video_path = download_youtube_video(
            url=video_str,
            output_dir=job_temp,
            progress_callback=lambda m, p: log(f"Stage 0/5: {m}", p * 0.10)
        )
    else:
        video_path = Path(video_path).resolve()
        if not video_path.exists():
            raise FileNotFoundError(f"Input video file not found: {video_path}")

    # 1. Audio Extraction
    log("Stage 1/5: Extracting audio from video...", 0.05)
    extracted_wav = job_temp / "extracted_audio.wav"
    extract_audio(video_path, extracted_wav)

    # 2. Transcription with faster-whisper (Word-level timestamps)
    log(f"Stage 2/5: Transcribing speech with faster-whisper ({whisper_size})...", 0.15)
    transcript_segments = transcribe_audio(
        extracted_wav,
        model_size=whisper_size,
        progress_callback=lambda m, p: log(f"Transcription: {m}", 0.15 + p * 0.20)
    )

    if not transcript_segments:
        raise RuntimeError("No spoken audio or transcript could be detected in the video.")

    # Flatten all words for clip subtitle alignment
    all_words = []
    for seg in transcript_segments:
        all_words.extend(seg.get("words", []))

    # Save full transcript
    transcript_file = job_output / "full_transcript.json"
    with open(transcript_file, "w", encoding="utf-8") as f:
        json.dump(transcript_segments, f, indent=2)

    # 3. AI Highlight Selection & Commentary Generation (Ollama)
    log(f"Stage 3/5: Curating viral moments and generating commentary with Ollama ({ollama_model})...", 0.40)
    curated_clips = curate_highlights_with_ollama(
        transcript_segments=transcript_segments,
        num_clips=num_clips,
        min_duration=min_duration,
        max_duration=max_duration,
        model_name=ollama_model,
        progress_callback=lambda m, p: log(f"Ollama Curation: {m}", 0.40 + p * 0.15)
    )

    if not curated_clips:
        raise RuntimeError("Failed to curate highlights from transcript.")

    # 4. Process each clip: TTS, Subtitles, FFmpeg Composition
    completed_clips = []
    total_clips = len(curated_clips)

    for idx, clip in enumerate(curated_clips, 1):
        clip_progress_base = 0.55 + ((idx - 1) / total_clips) * 0.40
        clip_step_size = 0.40 / total_clips

        clip_title = clip.get("title", f"Clip_{idx}")
        safe_title = slugify(clip_title)
        commentary_text = clip.get("commentary", "").strip()
        start_t = clip["start_time"]
        end_t = clip["end_time"]

        log(f"Stage 4/5: Processing Clip {idx}/{total_clips} ('{clip_title}' [{start_t:.1f}s - {end_t:.1f}s])...", clip_progress_base)

        # 4a. Voiceover Generation with Kokoro-ONNX TTS
        voiceover_wav = None
        if commentary_text:
            log(f"  Generating AI voice-over for clip {idx}...", clip_progress_base + clip_step_size * 0.2)
            vo_path = job_temp / f"voiceover_{idx}.wav"
            try:
                voiceover_wav = synthesize_commentary(
                    text=commentary_text,
                    output_path=vo_path,
                    voice=voice
                )
            except Exception as e:
                print(f"Warning: TTS failed for clip {idx} ({e}). Proceeding without voiceover.")
                voiceover_wav = None

        # 4b. Generate Animated Subtitles (.ass)
        log(f"  Generating animated subtitles for clip {idx}...", clip_progress_base + clip_step_size * 0.4)
        subtitle_ass = job_temp / f"subtitles_{idx}.ass"
        generate_animated_ass(
            words=all_words,
            clip_start=start_t,
            clip_end=end_t,
            output_ass=subtitle_ass
        )

        # 4c. FFmpeg 9:16 Render
        log(f"  Composing 9:16 vertical Short {idx} with FFmpeg...", clip_progress_base + clip_step_size * 0.7)
        final_mp4 = job_output / f"short_{idx}_{safe_title}.mp4"
        render_short_clip(
            source_video=video_path,
            start_time=start_t,
            end_time=end_t,
            output_mp4=final_mp4,
            voiceover_wav=voiceover_wav,
            subtitle_ass=subtitle_ass
        )

        completed_clips.append({
            "clip_number": idx,
            "title": clip_title,
            "start_time": start_t,
            "end_time": end_t,
            "duration": round(end_t - start_t, 2),
            "commentary": commentary_text,
            "file_path": str(final_mp4),
            "file_name": final_mp4.name
        })

    # Save summary metadata
    metadata_file = job_output / "summary.json"
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump({
            "session_id": session_id,
            "source_video": str(video_path),
            "total_clips": len(completed_clips),
            "clips": completed_clips
        }, f, indent=2)

    log("Stage 5/5: All clips exported successfully!", 1.0)
    return completed_clips

