def _final_feedback_by_score(overall_score):
    if overall_score >= 8.5:
        return "Strong interview performance. Focus on consistency and sharper business impact framing."
    if overall_score >= 7.0:
        return "Good baseline performance. Improve structure, relevance, and measurable outcomes to reach recruiter-ready excellence."
    if overall_score >= 5.5:
        return "Moderate performance. Focus on grammar clarity, STAR response quality, and confident ownership language."
    return "Needs significant improvement. Prioritize communication clarity, topic alignment, and structured impact-focused answers."


def build_candidate_overview(
    overall_score,
    feedback,
    llm_explanations,
    recommendations,
    priorities,
):
    section_insights = (feedback or {}).get("section_wise_insights", {})

    mistakes = []
    for section, items in section_insights.items():
        for item in items:
            if item.get("status") == "needs_improvement":
                mistakes.append({
                    "section": section,
                    "mistake": item.get("issue"),
                    "how_to_fix": item.get("correction"),
                })

    for item in (llm_explanations or {}).get("mistakes", []):
        mistakes.append({
            "section": item.get("section", "general"),
            "mistake": item.get("mistake"),
            "how_to_fix": item.get("fix"),
            "example": item.get("example"),
        })

    positives = list((feedback or {}).get("strengths", []))
    positives.extend((llm_explanations or {}).get("strengths", []))

    # Deduplicate while preserving order
    seen = set()
    unique_positives = []
    for value in positives:
        if value and value not in seen:
            unique_positives.append(value)
            seen.add(value)

    improvement_plan = {
        "top_priorities": priorities[:3],
        "recommended_actions": recommendations[:5],
        "quick_wins": [
            "Use STAR format for each project response.",
            "Add at least one measurable impact metric per answer.",
            "Replace uncertain phrases with assertive ownership language.",
        ],
    }

    return {
        "positives": unique_positives,
        "mistakes": mistakes[:15],
        "improvement_plan": improvement_plan,
        "final_feedback": _final_feedback_by_score(overall_score),
    }
