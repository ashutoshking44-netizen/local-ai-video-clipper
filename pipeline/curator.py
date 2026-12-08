import json
import re
import time
import subprocess
import requests
from pathlib import Path
from typing import List, Dict, Any, Callable
from .config import OLLAMA_BASE_URL, DEFAULT_OLLAMA_MODEL

def ensure_ollama_running():
    """Checks if Ollama server is responding; if not, starts it automatically in the background."""
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=1.5)
        if r.status_code == 200:
            return True
    except Exception:
        pass

    # Attempt to locate and launch ollama.exe serve
    import os
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    possible_paths = [
        Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe",
        Path("C:/Program Files/Ollama/ollama.exe")
    ]
    ollama_bin = None
    for p in possible_paths:
        if p.exists():
            ollama_bin = str(p)
            break

    if not ollama_bin:
        ollama_bin = "ollama"

    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = ""
    env["ROCR_VISIBLE_DEVICES"] = ""
    env["OLLAMA_LLM_LIBRARY"] = "cpu"
    env["OLLAMA_VULKAN"] = "0"

    print("Ollama daemon not detected. Starting Ollama in background...")
    try:
        # 0x08000000 = CREATE_NO_WINDOW on Windows
        subprocess.Popen(
            [ollama_bin, "serve"],
            env=env,
            creationflags=0x08000000,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        for _ in range(10):
            time.sleep(1)
            try:
                r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=1.5)
                if r.status_code == 200:
                    print("Ollama daemon successfully started and ready.")
                    return True
            except Exception:
                continue
    except Exception as e:
        print(f"Could not auto-start Ollama: {e}")

    return False

def curate_highlights_with_ollama(
    transcript_segments: List[Dict[str, Any]],
    num_clips: int = 3,
    min_duration: float = 30.0,
    max_duration: float = 60.0,
    model_name: str = DEFAULT_OLLAMA_MODEL,
    progress_callback: Callable[[str, float], None] | None = None
) -> List[Dict[str, Any]]:
    """
    Prompts Ollama to identify the most viral, captivating segments
    and write original commentary for each clip.
    """
    ensure_ollama_running()
    if progress_callback:
        progress_callback("Analyzing transcript with Ollama...", 0.1)

    if not transcript_segments:
        return []

    # Build a compact transcript representation with timestamps
    formatted_lines = []
    for s in transcript_segments:
        m_start, s_start = divmod(int(s["start"]), 60)
        m_end, s_end = divmod(int(s["end"]), 60)
        formatted_lines.append(f"[{m_start:02d}:{s_start:02d} - {m_end:02d}:{s_end:02d}] {s['text']}")

    transcript_text = "\n".join(formatted_lines)
    total_duration = transcript_segments[-1]["end"]

    system_prompt = (
        "You are an expert viral video editor and content producer for YouTube Shorts and TikTok. "
        "Your task is to analyze video transcripts, identify the most captivating, insightful, or hilarious moments, "
        "and create engaging short-form clips with original voiceover commentary."
    )

    user_prompt = f"""Analyze this video transcript and identify {num_clips} distinct, high-impact moments for YouTube Shorts.

Rules:
1. Each clip duration must be between {int(min_duration)} and {int(max_duration)} seconds.
2. Provide exact start_time and end_time in total seconds (e.g. 45.0, 85.5).
3. The moments should NOT overlap.
4. For each clip, write a catchy title (under 8 words).
5. For each clip, generate an original AI voice-over commentary (2 sentences, 15-30 words) that hooks the viewer or adds punchy context.

Transcript (Total Duration: {total_duration:.1f}s):
{transcript_text[:12000]}

Return STRICTLY a JSON list of objects without any conversational filler or explanation:
[
  {{
    "start_time": 15.0,
    "end_time": 55.0,
    "title": "Shocking Revelation About AI",
    "commentary": "Wait until you hear how this changes everything. What happens next completely caught everyone off guard!"
  }}
]
"""

    if progress_callback:
        progress_callback(f"Querying Ollama model '{model_name}'...", 0.4)

    payload = {
        "model": model_name,
        "prompt": f"{system_prompt}\n\n{user_prompt}",
        "stream": False,
        "options": {
            "temperature": 0.5,
            "top_p": 0.9,
            "num_predict": 1024
        }
    }

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=120
        )
        response.raise_for_status()
        raw_text = response.json().get("response", "")
    except Exception as e:
        print(f"Ollama request error: {e}")
        # Fallback heuristic if Ollama is unreachable or model fails
        return fallback_highlight_selection(transcript_segments, num_clips, min_duration, max_duration)

    clips = parse_ollama_json(raw_text)
    if not clips:
        print("Failed to parse JSON from Ollama response, using fallback curator.")
        return fallback_highlight_selection(transcript_segments, num_clips, min_duration, max_duration)

    # Sanitize and clamp timestamps
    sanitized = []
    for c in clips:
        start = float(c.get("start_time", 0))
        end = float(c.get("end_time", start + 35))
        duration = end - start
        
        if duration < min_duration:
            end = min(total_duration, start + min_duration)
        elif duration > max_duration:
            end = start + max_duration
            
        if end > total_duration:
            end = total_duration
            start = max(0.0, end - min_duration)

        sanitized.append({
            "start_time": round(start, 2),
            "end_time": round(end, 2),
            "duration": round(end - start, 2),
            "title": c.get("title", f"Viral Moment {len(sanitized)+1}"),
            "commentary": c.get("commentary", "Check out this incredible moment!")
        })

    if progress_callback:
        progress_callback(f"Ollama selected {len(sanitized)} viral moments.", 1.0)

    return sanitized


def parse_ollama_json(text: str) -> List[Dict[str, Any]]:
    """Extracts JSON array from text with regex resilience."""
    # Match ```json ... ``` blocks
    code_block = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    if code_block:
        text = code_block.group(1)
    else:
        # Match bare bracket array [ ... ]
        bracket_match = re.search(r"(\[.*\])", text, re.DOTALL)
        if bracket_match:
            text = bracket_match.group(1)
            
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def fallback_highlight_selection(
    segments: List[Dict[str, Any]],
    num_clips: int,
    min_duration: float,
    max_duration: float
) -> List[Dict[str, Any]]:
    """Fallback segmenter in case Ollama output cannot be reached or parsed."""
    if not segments:
        return []
        
    total_time = segments[-1]["end"]
    step = total_time / (num_clips + 1)
    clips = []
    
    for i in range(num_clips):
        start = round((i + 0.5) * step, 2)
        end = min(total_time, round(start + min_duration, 2))
        clips.append({
            "start_time": start,
            "end_time": end,
            "duration": round(end - start, 2),
            "title": f"Clip Highlight #{i+1}",
            "commentary": "Watch closely as this unexpected moment unfolds in the video."
        })
    return clips

