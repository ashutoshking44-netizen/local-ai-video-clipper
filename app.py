import os
import sys
from pathlib import Path
import gradio as gr

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.workflow import process_video_workflow
from pipeline.tts import AVAILABLE_VOICES
from pipeline.config import DEFAULT_OLLAMA_MODEL, WHISPER_MODEL_SIZE, OUTPUT_DIR

def run_gui(
    youtube_url,
    video_file,
    num_clips,
    min_duration,
    max_duration,
    voice,
    whisper_model,
    ollama_model,
    progress=gr.Progress(track_tqdm=True)
):
    target_input = None
    if youtube_url and youtube_url.strip():
        target_input = youtube_url.strip()
    elif video_file:
        target_input = video_file
    else:
        raise gr.Error("Please provide an input video: either paste a YouTube URL or upload a video file.")

    if min_duration >= max_duration:
        raise gr.Error("Minimum clip duration must be less than maximum duration.")

    progress(0.0, desc="Starting workflow...")
    
    logs = []
    def on_progress(msg: str, p: float):
        progress(p, desc=msg)
        logs.append(f"[{int(p*100)}%] {msg}")

    try:
        results = process_video_workflow(
            video_path=target_input,
            num_clips=int(num_clips),
            min_duration=float(min_duration),
            max_duration=float(max_duration),
            voice=voice,
            ollama_model=ollama_model.strip() or DEFAULT_OLLAMA_MODEL,
            whisper_size=whisper_model,
            status_callback=on_progress
        )
    except Exception as e:
        raise gr.Error(f"Workflow encountered an error: {str(e)}")

    if not results:
        return None, None, None, "No clips were generated. Check console logs."

    # Prepare outputs for preview
    video_previews = []
    details_md = "### 🎉 Finished Clips Ready for Export:\n\n"
    
    for r in results:
        video_previews.append(r["file_path"])
        details_md += (
            f"- **Clip {r['clip_number']}: {r['title']}**\n"
            f"  - ⏱ Duration: `{r['duration']}s` (`{r['start_time']}s` - `{r['end_time']}s`)\n"
            f"  - 🎙 AI Commentary: *\"{r['commentary']}\"*\n"
            f"  - 💾 Saved to: `{r['file_path']}`\n\n"
        )

    # Pad previews up to 3 slots for direct video playback
    v1 = video_previews[0] if len(video_previews) > 0 else None
    v2 = video_previews[1] if len(video_previews) > 1 else None
    v3 = video_previews[2] if len(video_previews) > 2 else None

    return v1, v2, v3, details_md


# Gradio App Layout
custom_theme = gr.themes.Soft(
    primary_hue="blue",
    secondary_hue="slate"
)

with gr.Blocks(title="Local AI Video Clipper") as demo:
    gr.Markdown(
        """
        # 🎬 Local AI Video Clipper & Shorts Generator
        ### 100% Free & Local • Optimized for Windows 11 (16GB RAM + NVIDIA GTX 1650 Ti)
        
        Import a video or **paste a YouTube link** to automatically:
        1. **Download & Transcribe** with `faster-whisper`.
        2. **Select Viral Moments** using `Ollama (Llama 3.2 3B)`.
        3. **Generate Voice-over** using local `Kokoro-ONNX TTS`.
        4. **Frame to 9:16** with blurred background & burned-in animated subtitles.
        """
    )

    with gr.Row():
        with gr.Column(scale=1):
            with gr.Tabs():
                with gr.TabItem("🔗 Direct YouTube Link"):
                    youtube_url_input = gr.Textbox(
                        label="YouTube Video URL",
                        placeholder="e.g. https://www.youtube.com/watch?v=... or https://youtu.be/...",
                        lines=2
                    )
                    gr.Markdown("💡 *Simply paste any YouTube link here. It will be downloaded and processed automatically.*")

                with gr.TabItem("📁 Upload Video File"):
                    input_video = gr.Video(label="Input Video File", sources=["upload"])

            with gr.Accordion("⚙ Advanced Configuration", open=False):
                num_clips_slider = gr.Slider(
                    minimum=1, maximum=5, value=3, step=1, label="Number of Clips to Generate"
                )
                with gr.Row():
                    min_dur = gr.Slider(minimum=15, maximum=45, value=30, step=5, label="Min Duration (s)")
                    max_dur = gr.Slider(minimum=35, maximum=75, value=60, step=5, label="Max Duration (s)")
                
                voice_dropdown = gr.Dropdown(
                    choices=AVAILABLE_VOICES,
                    value="af_heart",
                    label="AI Voice-Over Voice (Kokoro-ONNX)"
                )
                whisper_dropdown = gr.Dropdown(
                    choices=["tiny.en", "base.en", "small.en"],
                    value=WHISPER_MODEL_SIZE,
                    label="Whisper Transcription Model"
                )
                ollama_model_input = gr.Textbox(
                    value=DEFAULT_OLLAMA_MODEL,
                    label="Ollama LLM Model"
                )

            start_btn = gr.Button("🚀 Generate Shorts", variant="primary", size="lg")

        with gr.Column(scale=1):
            status_output = gr.Markdown("### Ready to process.\nPaste a YouTube link or upload a video and click **Generate Shorts**.")
            
            with gr.Tabs():
                with gr.TabItem("Clip #1 Preview"):
                    preview_1 = gr.Video(label="Short #1")
                with gr.TabItem("Clip #2 Preview"):
                    preview_2 = gr.Video(label="Short #2")
                with gr.TabItem("Clip #3 Preview"):
                    preview_3 = gr.Video(label="Short #3")

    start_btn.click(
        fn=run_gui,
        inputs=[
            youtube_url_input,
            input_video,
            num_clips_slider,
            min_dur,
            max_dur,
            voice_dropdown,
            whisper_dropdown,
            ollama_model_input
        ],
        outputs=[preview_1, preview_2, preview_3, status_output]
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True, theme=custom_theme)
