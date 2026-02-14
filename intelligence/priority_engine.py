def generate_priorities(
    master,
    language,
    content,
    behavior,
    speech=None,
    professional=None,
    semantic=None,
):
    issues = [
        ("Content Quality", content.score),
        ("Language Quality", language.score),
        ("Behavioral Confidence", behavior.score),
    ]
    if speech is not None:
        issues.append(("Speech Delivery", speech.score))
    if professional is not None:
        issues.append(("Professional Tone", professional.score))
    if semantic is not None:
        issues.append(("Topic Relevance", float(semantic.get("relevance_score", 0))))

    issues.sort(key=lambda item: item[1])
    return [name for name, _ in issues[:3]]
