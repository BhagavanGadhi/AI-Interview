import re

def analyze_sentence_structure(text):
    sentences = re.split(r"[.!?]", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return {
            "sentence_structure_score": 0,
            "avg_sentence_length": 0
        }

    total_words = sum(len(sentence.split()) for sentence in sentences)
    avg_sentence_length = total_words / len(sentences)

    # Ideal sentence length range = 12–20 words
    if 12 <= avg_sentence_length <= 20:
        score = 9
    elif 8 <= avg_sentence_length <= 25:
        score = 7
    else:
        score = 5

    return {
        "sentence_structure_score": score,
        "avg_sentence_length": round(avg_sentence_length, 2)
    }
