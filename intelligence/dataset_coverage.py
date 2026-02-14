import json
import re


def _load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return default


def _count_matches(text, terms):
    if not terms:
        return 0, []

    matched = []
    for term in terms:
        pattern = rf"\b{re.escape(str(term).lower())}\b"
        if re.search(pattern, text):
            matched.append(term)
    return len(matched), matched


def _flatten_content_lexicon(payload):
    terms = []
    if not isinstance(payload, dict):
        return terms
    for key, value in payload.items():
        if isinstance(value, list):
            terms.extend(value)
        elif isinstance(value, dict):
            for sub in value.values():
                if isinstance(sub, list):
                    terms.extend(sub)
    return terms


def generate_dataset_coverage(transcript):
    text = (transcript or "").lower()

    filler = _load_json("data/filler_words.json", {}).get("filler_words", [])
    behavioral = _load_json("data/behavioral_lexicon.json", {})
    content = _load_json("data/content_lexicon.json", {})
    slang = _load_json("data/slang_words.json", [])
    professional = _load_json("data/professional_words.json", [])
    negative_phrases = _load_json("data/negative_phrases.json", [])

    behavioral_terms = []
    if isinstance(behavioral, dict):
        for value in behavioral.values():
            if isinstance(value, list):
                behavioral_terms.extend(value)

    content_terms = _flatten_content_lexicon(content)

    datasets = {
        "filler_words": filler,
        "behavioral_lexicon": behavioral_terms,
        "content_lexicon": content_terms,
        "slang_words": slang,
        "professional_words": professional,
        "negative_phrases": negative_phrases,
    }

    coverage = {}
    total_terms = 0
    total_matched = 0

    for name, terms in datasets.items():
        matched_count, matched_terms = _count_matches(text, terms)
        term_count = len(terms)
        total_terms += term_count
        total_matched += matched_count
        coverage[name] = {
            "total_terms": term_count,
            "matched_terms_count": matched_count,
            "coverage_ratio": round((matched_count / term_count), 3) if term_count else 0.0,
            "sample_matched_terms": matched_terms[:10],
        }

    overall_ratio = round((total_matched / total_terms), 3) if total_terms else 0.0
    return {
        "overall_terms": total_terms,
        "overall_matched_terms": total_matched,
        "overall_coverage_ratio": overall_ratio,
        "by_dataset": coverage,
    }
