from pathlib import Path
from typing import List, Dict, Any

def format_ass_time(seconds: float) -> str:
    """Formats seconds to ASS timestamp format: H:MM:SS.cs"""
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def generate_animated_ass(
    words: List[Dict[str, Any]],
    clip_start: float,
    clip_end: float,
    output_ass: Path | str,
    highlight_color: str = "&H00D7FF&",  # Bright Gold / Yellow
    base_color: str = "&H00FFFFFF&",       # Crisp White
    outline_color: str = "&H00000000&",   # Deep Black
    max_words_per_line: int = 4
) -> Path:
    """
    Generates YouTube Shorts / TikTok style animated subtitles.
    Words within a phrase are highlighted in sync with the speaker's voice.
    """
    output_ass = Path(output_ass)
    output_ass.parent.mkdir(parents=True, exist_ok=True)

    # Filter words strictly belonging to this clip time window
    clip_words = []
    for w in words:
        w_start = w["start"]
        w_end = w["end"]
        if w_end > clip_start and w_start < clip_end:
            # Re-base timestamps relative to clip start (0.0s)
            rel_start = max(0.0, w_start - clip_start)
            rel_end = max(rel_start + 0.1, min(clip_end - clip_start, w_end - clip_start))
            clip_words.append({
                "word": w["word"].upper().strip(),
                "start": rel_start,
                "end": rel_end
            })

    # Chunk words into punchy short phrases (3-4 words per screen)
    chunks = []
    for i in range(0, len(clip_words), max_words_per_line):
        chunks.append(clip_words[i:i + max_words_per_line])

    ass_header = f"""[Script Info]
Title: TikTok Animated Subtitles
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ShortsDefault,Arial,72,{base_color},&H000000FF&,{outline_color},&H80000000&,1,0,0,0,100,100,0,0,1,6,3,2,60,60,520,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    dialogue_lines = []
    for chunk in chunks:
        if not chunk:
            continue
        chunk_start = chunk[0]["start"]
        chunk_end = chunk[-1]["end"]

        # For each word in the chunk, emit a time-sliced line where the active word is highlighted
        for idx, current_word in enumerate(chunk):
            w_start = current_word["start"]
            # Current word ends when the next word starts (or at chunk end)
            if idx + 1 < len(chunk):
                w_end = chunk[idx + 1]["start"]
            else:
                w_end = chunk_end

            w_end = max(w_start + 0.08, w_end)

            formatted_tokens = []
            for j, w in enumerate(chunk):
                if j == idx:
                    # Highlight active word with distinct color & slight scale pop
                    formatted_tokens.append(f"{{\\c{highlight_color}\\fscx108\\fscy108}}{w['word']}{{\\r}}")
                else:
                    formatted_tokens.append(f"{{\\c{base_color}}}{w['word']}")

            line_text = " ".join(formatted_tokens)
            dialogue_lines.append(
                f"Dialogue: 0,{format_ass_time(w_start)},{format_ass_time(w_end)},ShortsDefault,,0,0,0,,{line_text}"
            )

    full_content = ass_header + "\n".join(dialogue_lines) + "\n"
    output_ass.write_text(full_content, encoding="utf-8")
    return output_ass

