import re
from collections import Counter

def analyze_content_quality(text):
    words = re.findall(r"\b\w+\b", text.lower())
    total_words = len(words)

    if total_words == 0:
        return {
            "content_score": 0,
            "repetition_percent": 0,
            "unique_word_ratio": 0
        }

    word_counts = Counter(words)

    unique_words = len(word_counts)
    repetition_count = sum(count for count in word_counts.values() if count > 1)

    repetition_percent = (repetition_count / total_words) * 100
    unique_word_ratio = unique_words / total_words

    # Content scoring logic
    content_score = (
        (unique_word_ratio * 10) * 0.6 +
        (10 - repetition_percent / 10) * 0.4
    )

    return {
        "content_score": round(content_score, 2),
        "repetition_percent": round(repetition_percent, 2),
        "unique_word_ratio": round(unique_word_ratio, 2)
    }
