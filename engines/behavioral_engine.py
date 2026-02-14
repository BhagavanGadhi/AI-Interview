import re
import json
from core.schema import BehavioralResult

# -----------------------------
# DATASETS (can later move to json)
# -----------------------------

WEAK_CONFIDENCE_PHRASES = [
    "i think",
    "maybe",
    "kind of",
    "sort of",
    "i guess",
    "probably",
    "not sure",
    "i believe",
    "somewhat"
]

OWNERSHIP_PHRASES = [
    "i built",
    "i developed",
    "i implemented",
    "i designed",
    "i created",
    "i led",
    "i managed",
    "i delivered"
]

BLAME_PHRASES = [
    "they did not",
    "my team failed",
    "because of them",
    "not my fault",
    "they were responsible",
    "others did not"
]

NEGATIVE_TONE_WORDS = [
    "problem",
    "issue",
    "difficult",
    "failed",
    "mistake",
    "error",
    "bad",
    "struggle"
]

IMPACT_VERBS = [
    "improved",
    "optimized",
    "increased",
    "reduced",
    "enhanced",
    "delivered",
    "achieved",
    "boosted",
    "scaled",
    "automated"
]


def _load_behavioral_lexicon():
    try:
        with open("data/behavioral_lexicon.json", "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if isinstance(payload, dict):
            return payload
    except Exception:
        pass
    return {}

# -----------------------------
# HELPER FUNCTIONS
# -----------------------------

def count_occurrences(text, phrase_list):
    count = 0
    for phrase in phrase_list:
        count += len(re.findall(rf"\b{re.escape(phrase)}\b", text))
    return count


def detect_numbers(text):
    return len(re.findall(r"\d+%?|\d+\.\d+", text))


def normalize_score(value):
    return max(0, min(10, round(value, 2)))


# -----------------------------
# MAIN ANALYSIS FUNCTION
# -----------------------------

def analyze_behavior(text):

    text = text.lower()
    lexicon = _load_behavioral_lexicon()

    weak_conf = lexicon.get("weak_confidence_phrases", WEAK_CONFIDENCE_PHRASES)
    ownership = lexicon.get("ownership_phrases", OWNERSHIP_PHRASES)
    blame = lexicon.get("blame_phrases", BLAME_PHRASES)
    negative = lexicon.get("negative_tone_words", NEGATIVE_TONE_WORDS)
    impact = lexicon.get("impact_verbs", IMPACT_VERBS)

    weak_count = count_occurrences(text, weak_conf)
    ownership_count = count_occurrences(text, ownership)
    blame_count = count_occurrences(text, blame)
    negative_count = count_occurrences(text, negative)
    impact_count = count_occurrences(text, impact)
    numeric_achievements = detect_numbers(text)

    # -----------------------------
    # SCORING LOGIC (HEURISTIC)
    # -----------------------------

    confidence_score = 10 - (weak_count * 1.2)
    ownership_score = min(ownership_count * 1.5, 5)
    impact_score = min(impact_count * 1.5, 5)
    achievement_bonus = min(numeric_achievements * 1.5, 5)

    blame_penalty = blame_count * 2
    negativity_penalty = negative_count * 1

    base_score = (
        confidence_score
        + ownership_score
        + impact_score
        + achievement_bonus
        - blame_penalty
        - negativity_penalty
    )

    final_score = normalize_score(base_score)

    # -----------------------------
    # ML READY META STRUCTURE
    # -----------------------------

    meta = {
        "weak_confidence_count": weak_count,
        "ownership_count": ownership_count,
        "blame_count": blame_count,
        "negative_word_count": negative_count,
        "impact_verb_count": impact_count,
        "numeric_achievement_count": numeric_achievements
    }

    return BehavioralResult(
        score=final_score,
        confidence_score=round(confidence_score, 2),
        ownership_score=round(ownership_score, 2),
        impact_score=round(impact_score, 2),
        weak_confidence_phrases=weak_count,
        blame_phrases=blame_count,
        negative_tone_count=negative_count,
        achievement_count=numeric_achievements,
        meta=meta
    )
