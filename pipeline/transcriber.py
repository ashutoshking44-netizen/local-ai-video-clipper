import gc
from pathlib import Path
from typing import List, Dict, Any, Callable
from faster_whisper import WhisperModel
from .config import WHISPER_MODEL_SIZE

def transcribe_audio(
    audio_path: Path | str,
    model_size: str = WHISPER_MODEL_SIZE,
    device: str = "auto",
    compute_type: str = "default",
    progress_callback: Callable[[str, float], None] | None = None
) -> List[Dict[str, Any]]:
    """
    Transcribes audio using faster-whisper with word-level timestamps.
    Automatically unloads the model from RAM/VRAM immediately after completion.
    """
    if progress_callback:
        progress_callback("Loading faster-whisper model...", 0.1)

    # Determine optimal device and compute type for 1650 Ti / AMD CPU
    if device == "auto":
        try:
            import torch
            has_cuda = torch.cuda.is_available()
        except ImportError:
            has_cuda = False
            
        if has_cuda:
            device = "cuda"
            compute_type = "float16"
        else:
            device = "cpu"
            compute_type = "int8"

    print(f"Loading faster-whisper model '{model_size}' on {device} ({compute_type})...")
    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    if progress_callback:
        progress_callback("Transcribing speech with word-level timing...", 0.3)

    segments_generator, info = model.transcribe(
        str(audio_path),
        beam_size=5,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500)
    )

    print(f"Detected language '{info.language}' with probability {info.language_probability:.2f}")

    results = []
    for segment in segments_generator:
        words = []
        if segment.words:
            for w in segment.words:
                words.append({
                    "start": round(w.start, 3),
                    "end": round(w.end, 3),
                    "word": w.word.strip(),
                    "probability": round(w.probability, 3)
                })
        
        results.append({
            "id": segment.id,
            "start": round(segment.start, 3),
            "end": round(segment.end, 3),
            "text": segment.text.strip(),
            "words": words
        })

    # Memory Optimization: Explicitly release Whisper model
    del model
    del segments_generator
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass

    if progress_callback:
        progress_callback(f"Transcription complete: {len(results)} segments found.", 1.0)

    return results

