import gc
import soundfile as sf
import numpy as np
from pathlib import Path
from typing import Callable, List
from .config import KOKORO_MODEL_PATH, KOKORO_VOICES_PATH

AVAILABLE_VOICES = [
    "af_heart",   # Natural Female (Warm & Engaging)
    "af_bella",   # Upbeat Female
    "af_nicole",  # Expressive Female
    "am_adam",    # Authoritative Male
    "am_michael", # Friendly Male
    "am_fenrir"   # Energetic Male
]

class LocalTTS:
    def __init__(self, model_path: Path | str = KOKORO_MODEL_PATH, voices_path: Path | str = KOKORO_VOICES_PATH):
        self.model_path = Path(model_path)
        self.voices_path = Path(voices_path)
        self._kokoro = None

    def is_model_available(self) -> bool:
        return self.model_path.exists() and self.voices_path.exists()

    def load(self):
        if self._kokoro is None:
            if not self.is_model_available():
                raise FileNotFoundError(
                    f"Kokoro model files not found at {self.model_path} and {self.voices_path}."
                )
            from kokoro_onnx import Kokoro
            print("Loading Kokoro-ONNX TTS...")
            self._kokoro = Kokoro(str(self.model_path), str(self.voices_path))

    def generate_voiceover(
        self,
        text: str,
        output_wav: Path | str,
        voice: str = "af_heart",
        speed: float = 1.05,
        progress_callback: Callable[[str, float], None] | None = None
    ) -> Path:
        """
        Synthesizes commentary text into a high quality WAV file using Kokoro-ONNX.
        """
        output_wav = Path(output_wav)
        output_wav.parent.mkdir(parents=True, exist_ok=True)

        if progress_callback:
            progress_callback(f"Generating TTS voiceover with '{voice}'...", 0.3)

        self.load()

        # Generate audio samples (Kokoro outputs float32 samples at 24000 Hz)
        samples, sample_rate = self._kokoro.create(
            text=text,
            voice=voice,
            speed=speed,
            lang="en-us"
        )

        sf.write(str(output_wav), samples, sample_rate)

        if progress_callback:
            progress_callback("TTS voiceover generated successfully.", 1.0)

        return output_wav

    def unload(self):
        """Release memory immediately."""
        self._kokoro = None
        gc.collect()


def synthesize_commentary(
    text: str,
    output_path: Path | str,
    voice: str = "af_heart",
    speed: float = 1.05,
    progress_callback: Callable[[str, float], None] | None = None
) -> Path:
    """Convenience wrapper that runs TTS and unloads from memory."""
    tts = LocalTTS()
    try:
        return tts.generate_voiceover(text, output_path, voice=voice, speed=speed, progress_callback=progress_callback)
    finally:
        tts.unload()

