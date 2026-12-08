import argparse
import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.workflow import process_video_workflow
from pipeline.config import DEFAULT_OLLAMA_MODEL, WHISPER_MODEL_SIZE

def main():
    parser = argparse.ArgumentParser(description="Completely local AI video clipping workflow for YouTube Shorts.")
    parser.add_argument("-i", "--input", required=True, help="Path to input video file (.mp4, .mkv, .mov) or direct YouTube URL")
    parser.add_argument("-c", "--clips", type=int, default=3, help="Number of clips to generate (default: 3)")
    parser.add_argument("--min-duration", type=float, default=30.0, help="Minimum clip duration in seconds (default: 30)")
    parser.add_argument("--max-duration", type=float, default=60.0, help="Maximum clip duration in seconds (default: 60)")
    parser.add_argument("--voice", default="af_heart", help="Kokoro voice (default: af_heart)")
    parser.add_argument("--whisper-size", default=WHISPER_MODEL_SIZE, help="Whisper model size (default: base.en)")
    parser.add_argument("--ollama-model", default=DEFAULT_OLLAMA_MODEL, help="Ollama model (default: llama3.2:3b)")

    args = parser.parse_args()

    print(f"🎬 Processing Video: {args.input}")
    print(f"⚡ Target Clips: {args.clips} ({int(args.min_duration)}s - {int(args.max_duration)}s)")
    print(f"🎙 Voice: {args.voice} | LLM: {args.ollama_model} | Whisper: {args.whisper_size}\n")

    def on_progress(msg: str, progress: float):
        percent = int(progress * 100)
        bar = "█" * (percent // 5) + "-" * (20 - (percent // 5))
        print(f"\r[{bar}] {percent}% - {msg}", end="", flush=True)
        if progress >= 1.0:
            print()

    try:
        clips = process_video_workflow(
            video_path=args.input,
            num_clips=args.clips,
            min_duration=args.min_duration,
            max_duration=args.max_duration,
            voice=args.voice,
            ollama_model=args.ollama_model,
            whisper_size=args.whisper_size,
            status_callback=on_progress
        )

        print("\n" + "=" * 60)
        print(f"✅ Successfully created {len(clips)} vertical Shorts:")
        for c in clips:
            print(f"  • Clip #{c['clip_number']}: {c['title']} ({c['duration']}s)")
            print(f"    File: {c['file_path']}")
            print(f"    AI Commentary: \"{c['commentary']}\"\n")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Error during processing: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

