import json
import re
from collections import Counter


# ==============================
# Load Filler Words
# ==============================
def load_filler_words(path="data/filler_words.json"):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["filler_words"]


# ==============================
# Tokenizer
# ==============================
def tokenize(text):
    text = text.lower()
    words = re.findall(r"\b[a-z']+\b", text)
    return words


# ==============================
# FILLER WORD ANALYSIS
# ==============================
def analyze_filler_words(text, filler_words):
    words = tokenize(text)
    total_words = len(words)

    counter = Counter(words)
    filler_count = 0
    filler_freq = {}

    for word in filler_words:
        count = counter[word]
        if count > 0:
            filler_freq[word] = count
            filler_count += count

    filler_density = (filler_count / total_words * 100) if total_words > 0 else 0

    return {
        "total_words": total_words,
        "total_filler_count": filler_count,
        "filler_density_percent": round(filler_density, 2),
        "filler_word_frequency": filler_freq
    }


# ==============================
# PAUSE ANALYSIS
# (Based on punctuation and sentence breaks)
# ==============================
def analyze_pauses(text):
    sentences = re.split(r"[.!?]+", text)
    sentence_lengths = [len(tokenize(s)) for s in sentences if s.strip()]

    if not sentence_lengths:
        return {
            "avg_sentence_length": 0,
            "pause_score": 10
        }

    avg_length = sum(sentence_lengths) / len(sentence_lengths)

    # Ideal sentence length: 8–20 words
    if 8 <= avg_length <= 20:
        pause_score = 10
    elif 5 <= avg_length < 8 or 20 < avg_length <= 25:
        pause_score = 7
    else:
        pause_score = 4

    return {
        "avg_sentence_length": round(avg_length, 2),
        "pause_score": pause_score
    }


# ==============================
# REPETITION ANALYSIS
# ==============================
def analyze_repetition(text):
    words = tokenize(text)
    total_words = len(words)

    counter = Counter(words)
    repeated_words = {
        word: count for word, count in counter.items() if count > 3
    }

    repetition_penalty = min(len(repeated_words) * 0.5, 5)

    repetition_score = max(10 - repetition_penalty, 0)

    return {
        "repeated_words": repeated_words,
        "repetition_score": round(repetition_score, 2)
    }


# ==============================
# CLARITY SCORE
# ==============================
def calculate_clarity_score(filler_density_percent):
    if filler_density_percent == 0:
        return 10
    elif filler_density_percent < 3:
        return 9
    elif filler_density_percent < 6:
        return 7
    elif filler_density_percent < 10:
        return 5
    else:
        return 3
