import re
import json
from core.schema import ContentResult
from nlp.semantic_engine import analyze_semantic_relevance

# ----------------------------------
# DATASETS
# ----------------------------------

STAR_KEYWORDS = {
    "situation": ["in my college", "during my internship", "in my final year", "in a project"],
    "task": ["my task was", "i was responsible", "i needed to"],
    "action": ["i implemented", "i developed", "i designed", "i built", "i created"],
    "result": ["as a result", "which improved", "which increased", "which reduced", "we achieved"]
}

LOGICAL_CONNECTORS = [
    "because",
    "therefore",
    "however",
    "then",
    "finally",
    "so that"
]

TECHNICAL_WORDS = [
    "algorithm",
    "database",
    "api",
    "backend",
    "frontend",
    "model",
    "architecture",
    "optimization",
    "deployment",
    "scalability",
    "microservices",
    "machine learning"
]

GENERIC_PHRASES = [
    "i am studying",
    "my name is",
    "thank you",
    "i am interested",
    "hardworking",
    "self motivated"
]


def _load_content_lexicon():
    try:
        with open("data/content_lexicon.json", "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if isinstance(payload, dict):
            return payload
    except Exception:
        pass
    return {}

# ----------------------------------
# HELPERS
# ----------------------------------

def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


def count_occurrences(text, phrases):
    count = 0
    for phrase in phrases:
        count += len(re.findall(rf"\b{re.escape(phrase)}\b", text.lower()))
    return count


def normalize_score(value):
    return max(0, min(10, round(value, 2)))


# ----------------------------------
# MAIN ANALYSIS
# ----------------------------------

def analyze_content(
    text,
    job_description="General software engineering interview response.",
    required_skills=None
):
    lexicon = _load_content_lexicon()
    star_keywords = lexicon.get("star_keywords", STAR_KEYWORDS)
    logical_connectors = lexicon.get("logical_connectors", LOGICAL_CONNECTORS)
    technical_words = lexicon.get("technical_words", TECHNICAL_WORDS)
    generic_phrases = lexicon.get("generic_phrases", GENERIC_PHRASES)

    words = tokenize(text)
    total_words = len(words)

    if total_words == 0:
        return ContentResult(
            score=0,
            vocabulary_ratio=0,
            technical_word_count=0,
            star_score=0,
            logical_flow_score=0,
            repetition_penalty=0,
            achievement_count=0,
            depth_score=0,
            meta={}
        )

    # ----------------------------
    # VOCABULARY RICHNESS
    # ----------------------------

    unique_words = len(set(words))
    vocabulary_ratio = unique_words / total_words

    repetition_ratio = 1 - vocabulary_ratio
    repetition_penalty = repetition_ratio * 5

    # ----------------------------
    # TECHNICAL DEPTH
    # ----------------------------

    technical_word_count = count_occurrences(text, technical_words)
    technical_score = min(technical_word_count * 1.5, 5)

    # ----------------------------
    # STAR DETECTION
    # ----------------------------

    star_hits = 0
    for phase in star_keywords.values():
        if count_occurrences(text, phase) > 0:
            star_hits += 1

    star_score = star_hits * 2  # max 8

    # ----------------------------
    # LOGICAL FLOW
    # ----------------------------

    connector_count = count_occurrences(text, logical_connectors)
    logical_flow_score = min(connector_count * 1.5, 5)

    # ----------------------------
    # ACHIEVEMENTS
    # ----------------------------

    achievement_count = len(re.findall(r"\d+%?|\d+\.\d+", text))
    achievement_score = min(achievement_count * 2, 5)

    # ----------------------------
    # DEPTH ANALYSIS
    # ----------------------------

    generic_count = count_occurrences(text, generic_phrases)

    if total_words < 40:
        depth_penalty = 3
    elif total_words < 80:
        depth_penalty = 1.5
    else:
        depth_penalty = 0

    depth_score = max(0, 10 - depth_penalty - generic_count)

    # ----------------------------
    # FINAL SCORING
    # ----------------------------

    base_score = (
        (vocabulary_ratio * 10)
        + technical_score
        + star_score
        + logical_flow_score
        + achievement_score
        + depth_score
        - repetition_penalty
    )

    final_score = normalize_score(base_score / 5)

    required_skills = required_skills or []
    skill_matches = [
        skill for skill in required_skills
        if count_occurrences(text, [skill]) > 0
    ]
    skill_match_ratio = (
        len(skill_matches) / len(required_skills)
        if required_skills else 0
    )

    meta = {
        "unique_words": unique_words,
        "total_words": total_words,
        "technical_words": technical_word_count,
        "star_hits": star_hits,
        "connectors": connector_count,
        "achievements": achievement_count,
        "generic_phrases": generic_count,
        "required_skills": required_skills,
        "matched_skills": skill_matches,
        "skill_match_ratio": round(skill_match_ratio, 2),
        "source_text": text
    }

    reference_context = job_description
    if required_skills:
        reference_context = (
            f"{job_description}\nRequired skills: {', '.join(required_skills)}"
        )

    relevance = analyze_semantic_relevance(text, reference_context)
    relevance_score = relevance["relevance_score"]
    topic_deviation = relevance["topic_deviation"]
    meta["topic_deviation"] = topic_deviation

    return ContentResult(
        score=final_score,
        vocabulary_ratio=round(vocabulary_ratio, 2),
        technical_word_count=technical_word_count,
        star_score=round(star_score, 2),
        logical_flow_score=round(logical_flow_score, 2),
        repetition_penalty=round(repetition_penalty, 2),
        achievement_count=achievement_count,
        depth_score=round(depth_score, 2),
        relevance_score=round(relevance_score, 2),
        meta=meta
    )

