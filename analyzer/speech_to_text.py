import whisper
import torch
import librosa
import warnings
from pathlib import Path

MODEL_NAME = "base"


class TranscriptionError(Exception):
    pass


def load_whisper_model():
    print("Loading Whisper model...")
    try:
        model = whisper.load_model(MODEL_NAME)
        print("Model loaded successfully.")
        return model
    except Exception as exc:
        raise TranscriptionError(f"Failed to load Whisper model '{MODEL_NAME}': {exc}") from exc


def _get_audio_duration(file_path):
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FutureWarning)
            warnings.filterwarnings("ignore", category=UserWarning)
            return float(librosa.get_duration(path=file_path))
    except Exception:
        return 0.0


def transcribe_audio_with_metadata(model, file_path):
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    print("Transcribing:", file_path)
    try:
        result = model.transcribe(str(path), fp16=torch.cuda.is_available())
        transcript = (result.get("text") or "").strip()
        if not transcript:
            raise TranscriptionError("Transcription returned empty transcript.")

        duration = _get_audio_duration(str(path))
        return {
            "transcript": transcript,
            "duration_seconds": round(duration, 2),
            "language": result.get("language", "unknown"),
        }
    except Exception as exc:
        raise TranscriptionError(f"Failed during transcription: {exc}") from exc

def transcribe_audio(model, file_path):
    payload = transcribe_audio_with_metadata(model, file_path)
    return payload["transcript"]
