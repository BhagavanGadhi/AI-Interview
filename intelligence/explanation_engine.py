def explain_language(language):
    explanations = []

    if language.grammar_errors > 0:
        explanations.append({
            "metric": "Grammar Accuracy",
            "issue": f"{language.grammar_errors} grammar errors detected.",
            "impact": "Grammar issues reduce clarity and professional perception.",
            "fix": "Practice structured sentence formation and use grammar tools.",
            "example": "Instead of 'I am build project', say 'I built a project using Python.'"
        })

    if getattr(language, "score", 10) < 7:
        explanations.append({
            "metric": "Language Quality",
            "issue": "Language quality score is below expected recruiter benchmark.",
            "impact": "May indicate shallow articulation of ideas.",
            "fix": "Use precise technical vocabulary and concise sentence structure.",
            "example": "Replace 'good project' with 'scalable REST backend with caching'."
        })

    return explanations


def explain_content(content):
    explanations = []

    if getattr(content, "star_score", 10) < 5:
        explanations.append({
            "metric": "STAR Structure",
            "issue": "Answer lacks structured storytelling.",
            "impact": "Recruiters struggle to evaluate your problem-solving depth.",
            "fix": "Follow Situation -> Task -> Action -> Result format.",
            "example": "In internship (Situation), I optimized API latency (Task), added Redis caching (Action), and reduced response time by 35% (Result)."
        })

    if content.achievement_count == 0:
        explanations.append({
            "metric": "Measurable Impact",
            "issue": "No measurable achievements detected.",
            "impact": "Perceived impact is low in recruiter review.",
            "fix": "Add metrics like percentages, counts, or latency improvements.",
            "example": "Reduced bug rate by 22% and improved release speed by 30%."
        })

    if getattr(content, "depth_score", 10) < 4:
        explanations.append({
            "metric": "Technical Depth",
            "issue": "Response depth is low.",
            "impact": "Signals weak applied engineering understanding.",
            "fix": "Describe architecture, tradeoffs, and implementation details.",
            "example": "Explain why you chose async processing, indexing, and test strategy."
        })

    return explanations


def explain_behavior(behavior):
    explanations = []
    if behavior.weak_confidence_phrases > 3:
        explanations.append({
            "metric": "Confidence Language",
            "issue": f"{behavior.weak_confidence_phrases} weak-confidence phrases detected.",
            "impact": "Interview responses can sound uncertain to recruiters.",
            "fix": "Use assertive language with ownership and impact.",
            "example": "Replace 'maybe I helped' with 'I led implementation and reduced latency by 25%.'"
        })

    if behavior.blame_phrases > 2:
        explanations.append({
            "metric": "Ownership Tone",
            "issue": "Blame-oriented phrasing detected.",
            "impact": "Signals weak accountability in team environments.",
            "fix": "Focus on what you controlled and improved.",
            "example": "Replace 'team failed' with 'I introduced tests and reduced regressions.'"
        })
    return explanations


def explain_professional(professional):
    explanations = []
    if professional.slang_count > 0:
        explanations.append({
            "metric": "Professional Tone",
            "issue": f"{professional.slang_count} slang usage instances found.",
            "impact": "Reduces professional impression in formal interviews.",
            "fix": "Use formal and precise wording.",
            "example": "Replace casual words with role-specific technical terminology."
        })
    return explanations


def generate_explanations(*args):
    # Supports both signatures:
    # 1) generate_explanations(speech, language, content)
    # 2) generate_explanations(master, speech, language, content, behavior, professional)
    if len(args) >= 6:
        _, speech, language, content, behavior, professional = args[:6]
    elif len(args) == 3:
        speech, language, content = args
        behavior = None
        professional = None
    else:
        raise ValueError("Invalid arguments for generate_explanations")

    payload = {
        "language": explain_language(language),
        "content": explain_content(content),
        "speech": [{
            "metric": "Fluency",
            "issue": f"Filler density is {getattr(speech, 'filler_density', 0)}.",
            "impact": "Frequent fillers reduce confidence impression.",
            "fix": "Use short pauses instead of filler words.",
            "example": "Replace 'um... basically...' with a 1-second pause."
        }] if getattr(speech, "filler_density", 0) > 3 else []
    }
    if behavior is not None:
        payload["behavior"] = explain_behavior(behavior)
    if professional is not None:
        payload["professional"] = explain_professional(professional)
    return payload
