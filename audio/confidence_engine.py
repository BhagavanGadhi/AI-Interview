import librosa
import numpy as np
import warnings
from dataclasses import dataclass


@dataclass
class VoiceConfidenceResult:
    score: float
    rms_variance: float
    pitch_variance: float
    speaking_rate: float
    silence_ratio: float
    hesitation_duration: float


def normalize(value):
    return round(max(0, min(value, 100)) / 10, 2)


def analyze_voice_confidence(audio_path: str | None) -> VoiceConfidenceResult:
    if not audio_path:
        return VoiceConfidenceResult(
            score=5.0,
            rms_variance=0,
            pitch_variance=0,
            speaking_rate=0,
            silence_ratio=1,
            hesitation_duration=0,
        )
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message="PySoundFile failed. Trying audioread instead.",
                category=UserWarning
            )
            warnings.filterwarnings(
                "ignore",
                message="librosa.core.audio.__audioread_load",
                category=FutureWarning
            )
            y, sr = librosa.load(audio_path, sr=None)

        duration = librosa.get_duration(y=y, sr=sr)

        # RMS energy
        rms = librosa.feature.rms(y=y)[0]
        rms_variance = float(np.var(rms))

        # Pitch tracking
        pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
        pitch_values = pitches[magnitudes > np.median(magnitudes)]
        pitch_variance = float(np.var(pitch_values)) if len(pitch_values) > 0 else 0

        # Silence detection
        silence = librosa.effects.split(y, top_db=30)
        silence_ratio = 1 - (sum([end - start for start, end in silence]) / len(y))

        # Speaking rate approximation
        speaking_rate = len(y) / duration if duration > 0 else 0

        # Hesitation proxy
        hesitation_duration = silence_ratio * duration

        score = normalize(
            100
            - (rms_variance * 50)
            - (pitch_variance * 0.01)
            - (silence_ratio * 100)
        )

        return VoiceConfidenceResult(
            score=score,
            rms_variance=round(rms_variance, 4),
            pitch_variance=round(pitch_variance, 4),
            speaking_rate=round(speaking_rate, 2),
            silence_ratio=round(silence_ratio, 2),
            hesitation_duration=round(hesitation_duration, 2),
        )

    except Exception as e:
        # Production-safe fallback
        return VoiceConfidenceResult(
            score=5.0,
            rms_variance=0,
            pitch_variance=0,
            speaking_rate=0,
            silence_ratio=1,
            hesitation_duration=0,
        )
