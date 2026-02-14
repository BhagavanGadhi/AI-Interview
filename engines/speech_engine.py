import re
import json
from core.schema import SpeechResult
from audio.confidence_engine import analyze_voice_confidence


def normalize(value):
    return round(max(0, min(value, 100)) / 10, 2)


def _load_filler_words():
    default_fillers = ["um", "uh", "like", "you know", "basically", "actually"]
    try:
        with open("data/filler_words.json", "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            words = payload.get("filler_words", [])
            return words if isinstance(words, list) and words else default_fillers
    except Exception:
        pass
    return default_fillers


def analyze_speech(text, audio_path=None):

    words = re.findall(r'\b\w+\b', text.lower())
    total_words = len(words)

    fillers = _load_filler_words()
    total_fillers = sum(text.lower().count(f) for f in fillers)

    filler_density = (total_fillers / total_words) * 100 if total_words else 0

    unique_words = len(set(words))
    repetition_ratio = (1 - unique_words / total_words) * 100 if total_words else 0

    bigrams = list(zip(words, words[1:]))
    trigram = list(zip(words, words[1:], words[2:]))

    bigram_repetition = (1 - len(set(bigrams)) / len(bigrams)) * 100 if bigrams else 0
    trigram_repetition = (1 - len(set(trigram)) / len(trigram)) * 100 if trigram else 0
    voice_conf = analyze_voice_confidence(audio_path)
    confidence_score = getattr(voice_conf, "score", 5.0)

    sentences = re.split(r'[.!?]', text)
    short_sentences = [s for s in sentences if len(s.split()) <= 2]
    pause_penalty = (len(short_sentences) / len(sentences)) * 100 if sentences else 0
    pause_score = normalize(100 - pause_penalty)

    clarity_score = normalize(100 - filler_density)

    score = round(
        (clarity_score * 0.4) +
        (pause_score * 0.3) +
        (normalize(100 - repetition_ratio) * 0.3),
        2
    )
    return SpeechResult(
        score=score,
        filler_density=round(filler_density, 2),
        filler_count=total_fillers,
        repetition_ratio=round(repetition_ratio, 2),
        bigram_repetition=round(bigram_repetition, 2),
        trigram_repetition=round(trigram_repetition, 2),
        pause_score=pause_score,
        clarity_score=clarity_score,
        confidence_score=confidence_score
    )
