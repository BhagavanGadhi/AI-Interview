import re

try:
    import language_tool_python
except Exception:
    language_tool_python = None


_TOOL = None


def _get_tool():
    global _TOOL
    if _TOOL is not None:
        return _TOOL
    if language_tool_python is None:
        return None
    try:
        _TOOL = language_tool_python.LanguageTool("en-US")
        return _TOOL
    except Exception:
        return None


def _heuristic_error_count(text):
    errors = 0
    if re.search(r"\b(i|he|she|they)\s+(is|are)\b", text.lower()):
        errors += 1
    if "  " in text:
        errors += 1
    fragments = [s for s in re.split(r"[.!?]+", text) if s.strip() and len(s.split()) < 3]
    errors += len(fragments)
    return errors


def analyze_grammar(text):
    tool = _get_tool()
    if tool is None:
        total_errors = _heuristic_error_count(text)
        score = max(0, 10 - total_errors * 0.5)
        return {
            "grammar_score": round(score, 2),
            "total_errors": total_errors,
            "grammar_errors": total_errors,
            "spelling_errors": 0,
            "punctuation_errors": 0,
            "provider": "heuristic_fallback",
        }

    matches = tool.check(text)

    grammar_errors = 0
    spelling_errors = 0
    punctuation_errors = 0

    for match in matches:
        if match.ruleIssueType == "grammar":
            grammar_errors += 1
        elif match.ruleIssueType == "misspelling":
            spelling_errors += 1
        elif match.ruleIssueType == "typographical":
            punctuation_errors += 1

    total_errors = len(matches)
    score = max(0, 10 - total_errors * 0.5)

    return {
        "grammar_score": round(score, 2),
        "total_errors": total_errors,
        "grammar_errors": grammar_errors,
        "spelling_errors": spelling_errors,
        "punctuation_errors": punctuation_errors,
        "provider": "language_tool_python",
    }


def generate_corrections(text, max_items=8):
    tool = _get_tool()
    if tool is None:
        corrections = []
        if re.search(r"\bi am build\b", text.lower()):
            corrections.append({
                "message": "Incorrect verb form.",
                "context": "i am build",
                "suggestion": "I am building / I built",
                "rule_id": "heuristic_verb_form",
            })
        return {
            "total_detected": len(corrections),
            "corrections": corrections,
            "corrected_text_preview": text[:600],
            "provider": "heuristic_fallback",
        }

    matches = tool.check(text)
    corrections = []

    for match in matches:
        replacements = getattr(match, "replacements", []) or []
        if not replacements:
            continue

        start = max(0, match.offset - 20)
        end = min(len(text), match.offset + match.errorLength + 20)
        snippet = text[start:end].replace("\n", " ").strip()

        corrections.append({
            "message": match.message,
            "context": snippet,
            "suggestion": replacements[0],
            "rule_id": getattr(match, "ruleId", "unknown"),
        })
        if len(corrections) >= max_items:
            break

    corrected_text = tool.correct(text) if matches else text
    return {
        "total_detected": len(matches),
        "corrections": corrections,
        "corrected_text_preview": corrected_text[:600],
        "provider": "language_tool_python",
    }
