from pathlib import Path
from faster_whisper import WhisperModel
import traceback

# Base directory = backend/
BASE_DIR = Path(__file__).resolve().parent.parent

# Audio file path
audio_path = BASE_DIR / "media" / "sources" / "aud.mp3"

print("=" * 60)
print("Audio Path:", audio_path)
print("File Exists:", audio_path.exists())
print("=" * 60)

print("Loading Whisper model...")

model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8",
)

print("Model loaded successfully.")
print("Starting transcription...\n")

try:
    segments, info = model.transcribe(
        str(audio_path),
        beam_size=5,
    )

    # Force the generator to execute
    segments = list(segments)

    print("=" * 60)
    print("Transcription completed successfully!")
    print(f"Detected language: {info.language}")
    print(f"Language probability: {info.language_probability:.2f}")
    print("=" * 60)

    for segment in segments:
        print(
            f"[{segment.start:.2f}s - {segment.end:.2f}s] "
            f"{segment.text}"
        )

except Exception as e:
    print("\nERROR DURING TRANSCRIPTION")
    print(type(e).__name__, e)
    traceback.print_exc()