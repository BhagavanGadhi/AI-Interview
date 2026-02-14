def analyze_behavioral_patterns(text):

    low_confidence_phrases = [
        "i think",
        "maybe",
        "probably",
        "i guess",
        "not sure",
        "kind of",
        "sort of"
    ]

    text_lower = text.lower()

    penalty = 0
    for phrase in low_confidence_phrases:
        penalty += text_lower.count(phrase)

    behavioral_score = max(10 - penalty, 0)

    return {
        "behavioral_score": behavioral_score,
        "low_confidence_count": penalty
    }
