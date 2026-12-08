# 🎬 Local AI Video Clipper for Windows 11

A completely **free, 100% offline, local AI video editing workflow** designed for Windows 11 with 16GB RAM. Transform long horizontal videos into engaging, vertical 9:16 YouTube Shorts and TikToks with original AI voiceover commentary and animated karaoke subtitles.

Zero cloud dependencies. Zero paid API keys. No subscriptions.

---

## 🚀 Quick Start

### Option 1: Double-Click Launcher (Recommended)
Simply double-click `launch.bat` in this folder. It will:
1. Ensure the background Ollama AI service is running.
2. Launch the Gradio web dashboard at `http://127.0.0.1:7860`.
3. Open your default web browser automatically.

### Option 2: Command Line (CLI)
You can run automated batch clipping directly from the command prompt or PowerShell with either a local file or a YouTube link:
```powershell
# With a local file:
.\.venv\Scripts\python.exe cli.py -i "path\to\your_video.mp4" --clips 3 --voice af_heart

# Or directly with a YouTube URL:
.\.venv\Scripts\python.exe cli.py -i "https://www.youtube.com/watch?v=VIDEO_ID" --clips 3 --voice af_heart
```

---

## 🌟 How the Workflow Operates (Step-by-Step)

```mermaid
flowchart TD
    A["1. Long Video Import (.mp4, .mkv, .mov) or YouTube URL"] --> B["2. Audio Extraction (FFmpeg 16kHz WAV)"]
    B --> C["3. faster-whisper Transcription (Word-Level Timing)"]
    C --> D["4. Ollama (Llama 3.2 3B) Viral Moment Curation"]
    D --> E["5. Original AI Commentary & Hook Generation"]
    E --> F["6. Kokoro-ONNX Local TTS Voiceover (.wav)"]
    C --> G["7. Animated ASS Subtitles (Karaoke Active-Word Style)"]
    F --> H["8. FFmpeg Audio Ducking & Voiceover Overlay"]
    G --> I["9. FFmpeg 9:16 Composition (Blurred Background + Sharp Center)"]
    H --> I
    I --> J["10. Finished 1080x1920 Shorts Exported to /output/"]
```

1. **Import Long Video**: Accepts standard video formats (`.mp4`, `.mkv`, `.mov`, `.avi`, `.webm`).
2. **Audio Extraction**: Extracts 16kHz mono audio optimized for Whisper.
3. **Word-Level Transcription**: Uses `faster-whisper` (`base.en` or `small.en`) to obtain timestamped words. Unloads from memory immediately after transcription.
4. **AI Moment Curation**: Prompts local `llama3.2:3b` via Ollama to detect the top engaging moments between 30 and 60 seconds.
5. **AI Commentary Generation**: The LLM writes a 2-sentence hook/commentary reacting to or summarizing each clip.
6. **Local Natural Voiceover**: Synthesizes the commentary with **Kokoro-ONNX**, a human-sounding English voice engine (~80MB model) running locally on CPU.
7. **Animated Subtitles**: Converts word timestamps into dynamic `.ass` karaoke captions with active word highlighting, thick outlines, and drop shadows centered in the optimal Shorts safe zone.
8. **Audio Ducking**: FFmpeg reduces the original video audio volume and layers the AI voiceover commentary smoothly on top.
9. **Vertical 9:16 Conversion**: FFmpeg scales and blurs the background to fill 1080x1920, centers the original sharp video, and burns in the styled subtitles.
10. **Export**: Saves all finished clips into `output/job_<timestamp>/` with an accompanying `summary.json` and `full_transcript.json`.

---

## 🛠 Hardware & System Optimizations for 16GB RAM

- **AMD Ryzen 5 4600H (6 Cores / 12 Threads)**: Handles multi-threaded audio processing, Kokoro speech synthesis, and FFmpeg video encoding efficiently.
- **Sequential Pipeline**: AI models run one at a time. Whisper transcribes and clears memory; then Ollama runs and clears memory; then Kokoro synthesizes. Total peak RAM footprint stays below **4–5 GB**, leaving 11+ GB headroom for Windows 11.
- **Hybrid GPU Laptop Compatibility**: Configured to avoid driver conflicts between AMD Radeon integrated graphics and discrete NVIDIA cards during local LLM execution.

---

## 🎙 Available Local Voices (Kokoro-ONNX)

| Voice ID | Gender / Accent | Style |
| :--- | :--- | :--- |
| `af_heart` | Female (US) | Warm, expressive, very natural (Default) |
| `af_bella` | Female (US) | Upbeat, energetic |
| `af_nicole` | Female (US) | Clear, professional |
| `am_adam` | Male (US) | Authoritative, podcast-style |
| `am_michael` | Male (US) | Friendly, conversational |
| `am_fenrir` | Male (US) | Deep, dramatic |

---

## 📂 Folder Structure

```
Video clipper/
├── app.py                 # Gradio Web Interface
├── cli.py                 # Command-line interface
├── launch.bat             # One-click Windows desktop launcher
├── pipeline/
│   ├── config.py          # Central paths and environment flags
│   ├── audio.py           # Audio extraction with FFmpeg
│   ├── transcriber.py     # faster-whisper with memory unloading
│   ├── curator.py         # Ollama prompt & JSON parser
│   ├── tts.py             # Kokoro-ONNX voiceover engine
│   ├── subtitles.py       # Animated ASS karaoke subtitle generator
│   ├── composer.py        # FFmpeg 9:16 layout & audio ducking
│   └── workflow.py        # End-to-end pipeline coordinator
├── models/
│   ├── kokoro-v0_19.onnx  # Local ONNX voice model
│   └── voices-v1.0.bin    # 50+ local voice embeddings
├── output/                # Finished 9:16 Shorts exported here
└── temp/                  # Working directory for intermediate audio/subs
```

