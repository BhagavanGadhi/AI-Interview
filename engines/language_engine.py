import re
from core.schema import LanguageResult


# ------------------ Utility ------------------

def normalize_to_10(value, max_value=100):
    """
    Converts 0–100 scale into 0–10
    """
    value = max(0, min(value, max_value))
    return round((value / max_value) * 10, 2)


# ------------------ Grammar Analysis ------------------

def analyze_basic_grammar(text):

    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    words = re.findall(r'\b\w+\b', text)

    grammar_errors = 0

    # 1. Very short sentence (fragment)
    for sentence in sentences:
        if len(sentence.split()) < 3:
            grammar_errors += 1

    # 2. Basic subject-verb mismatch heuristic
    if re.search(r'\b(I|He|She|They)\s+(is|are)\b', text):
        grammar_errors += 1

    # 3. Double spaces
    if "  " in text:
        grammar_errors += 1

    grammar_score_raw = max(100 - (grammar_errors * 10), 0)

    return normalize_to_10(grammar_score_raw), grammar_errors


# ------------------ Sentence Complexity ------------------

def analyze_complexity(text):

    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    words = re.findall(r'\b\w+\b', text)

    if not sentences:
        return 0, 0

    avg_length = len(words) / len(sentences)

    # Ideal average sentence length = 12–18 words
    deviation = abs(avg_length - 15)

    complexity_raw = max(100 - deviation * 5, 0)

    return normalize_to_10(complexity_raw), round(avg_length, 2)


# ------------------ Passive Voice Detection ------------------

def analyze_passive_voice(text):

    passive_patterns = r'\b(is|was|were|been|being)\s+\w+ed\b'
    passive_count = len(re.findall(passive_patterns, text.lower()))

    penalty = passive_count * 5
    passive_raw = max(100 - penalty, 0)

    return passive_count, normalize_to_10(passive_raw)


# ------------------ Readability Score ------------------

def analyze_readability(text):

    words = re.findall(r'\b\w+\b', text)
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return 0

    avg_sentence_length = len(words) / len(sentences)

    readability_raw = max(100 - abs(avg_sentence_length - 15) * 4, 0)

    return normalize_to_10(readability_raw)


# ------------------ MAIN FUNCTION ------------------

def analyze_language(text):

    grammar_score, grammar_errors = analyze_basic_grammar(text)

    complexity_score, avg_sentence_length = analyze_complexity(text)

    passive_count, passive_score = analyze_passive_voice(text)

    readability_score = analyze_readability(text)

    final_score = round(
        (grammar_score * 0.4) +
        (complexity_score * 0.25) +
        (passive_score * 0.15) +
        (readability_score * 0.2),
        2
    )

    return LanguageResult(
        score=final_score,
        grammar_score=grammar_score,
        complexity_score=complexity_score,
        avg_sentence_length=avg_sentence_length,
        passive_count=passive_count,
        readability_score=readability_score,
        grammar_errors=grammar_errors
    )
