def detect_risks(*args):
    # Supports both signatures:
    # 1) detect_risks(behavior, language, content)
    # 2) detect_risks(language, behavior, content)
    if len(args) != 3:
        raise ValueError("detect_risks expects 3 arguments")

    a, b, content = args
    if hasattr(a, "grammar_errors"):
        language = a
        behavior = b
    else:
        behavior = a
        language = b

    risks = []
    text = str(getattr(content, "meta", {}).get("source_text", "")).lower()

    if behavior.blame_phrases > 2:
        risks.append({
            "risk": "Blame Orientation",
            "severity": "High",
            "reason": "Frequent blaming language detected.",
            "recommendation": "Use ownership-based phrasing focused on your actions."
        })

    if behavior.weak_confidence_phrases > 3:
        risks.append({
            "risk": "Low Confidence Language",
            "severity": "Medium",
            "reason": "Frequent uncertain expressions detected.",
            "recommendation": "Replace hedging phrases with assertive outcome-oriented wording."
        })

    if language.grammar_errors > 5:
        risks.append({
            "risk": "Communication Clarity",
            "severity": "Medium",
            "reason": "High grammar error count reduces readability.",
            "recommendation": "Use shorter sentences and grammar validation before interviews."
        })

    if getattr(content, "depth_score", 10) < 3:
        risks.append({
            "risk": "Shallow Technical Depth",
            "severity": "High",
            "reason": "Insufficient technical elaboration detected.",
            "recommendation": "Explain tools, architecture, tradeoffs, and design decisions."
        })

    if getattr(content, "star_score", 10) < 5:
        risks.append({
            "risk": "Weak Story Structure",
            "severity": "Medium",
            "reason": "STAR structure is not clearly present.",
            "recommendation": "Present answers in Situation-Task-Action-Result sequence."
        })

    if behavior.negative_tone_count > 5:
        risks.append({
            "risk": "Excessive Negativity",
            "severity": "Medium",
            "reason": "High negative sentiment and problem-focused wording detected.",
            "recommendation": "Reframe challenges around resolution, ownership, and outcomes."
        })

    contradiction_pairs = [
        ("i have no experience", "i led"),
        ("i dont know", "i implemented"),
        ("never worked", "in my internship"),
    ]
    for left, right in contradiction_pairs:
        if left in text and right in text:
            risks.append({
                "risk": "Potential Contradiction",
                "severity": "High",
                "reason": f"Conflicting statements detected: '{left}' and '{right}'.",
                "recommendation": "Keep timeline and claims internally consistent with evidence."
            })
            break

    credibility_markers = [
        "honestly",
        "to be honest",
        "believe me",
        "trust me",
    ]
    marker_hits = sum(1 for marker in credibility_markers if marker in text)
    if marker_hits >= 2:
        risks.append({
            "risk": "Credibility Signaling",
            "severity": "Low",
            "reason": "Frequent credibility-asserting phrases detected.",
            "recommendation": "Use factual evidence and measurable outcomes instead of emphasis words."
        })

    return risks
