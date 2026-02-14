import json
import re
from core.schema import ProfessionalResult

# ----------------------------
# LOAD DATASETS
# ----------------------------

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

SLANG_WORDS = load_json("data/slang_words.json")
PROFESSIONAL_WORDS = load_json("data/professional_words.json")

TECHNICAL_TERMS = [
    "algorithm",
    "api",
    "database",
    "backend",
    "frontend",
    "cloud",
    "microservices",
    "machine learning",
    "optimization",
    "deployment",
    "architecture",
    "scalable",
    "performance"
]

INFORMAL_PHRASES = [
    "i think",
    "i guess",
    "maybe",
    "kind of",
    "sort of",
    "you know"
]

# ----------------------------
# HELPERS
# ----------------------------

def count_occurrences(text, word_list):
    count = 0
    for word in word_list:
        count += len(re.findall(rf"\b{re.escape(word)}\b", text.lower()))
    return count


def normalize(score):
    return max(0, min(10, round(score, 2)))


# ----------------------------
# MAIN FUNCTION
# ----------------------------

def analyze_professional(text):

    total_words = len(re.findall(r"\b\w+\b", text))

    slang_count = count_occurrences(text, SLANG_WORDS)
    informal_count = count_occurrences(text, INFORMAL_PHRASES)
    professional_word_count = count_occurrences(text, PROFESSIONAL_WORDS)
    technical_word_count = count_occurrences(text, TECHNICAL_TERMS)

    # ----------------------------
    # SCORING LOGIC
    # ----------------------------

    base_score = 7  # neutral starting point

    # Penalties
    base_score -= slang_count * 1.5
    base_score -= informal_count * 1.0

    # Rewards
    base_score += professional_word_count * 0.8
    base_score += technical_word_count * 0.6

    # Formal length bonus
    if total_words > 80:
        base_score += 1

    final_score = normalize(base_score)

    return ProfessionalResult(
        score=final_score,
        slang_count=slang_count,
        informal_count=informal_count,
        professional_word_count=professional_word_count,
        technical_word_count=technical_word_count
    )
