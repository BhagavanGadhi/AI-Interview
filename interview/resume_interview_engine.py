from collections import Counter


def _safe_average(values):
    if not values:
        return 0.0
    return round(sum(values) / len(values), 2)


def _aggregate_score_blocks(score_blocks):
    if not score_blocks:
        return {}

    keys = set()
    for block in score_blocks:
        keys.update(block.keys())

    aggregate = {}
    for key in keys:
        values = []
        for block in score_blocks:
            value = block.get(key, {})
            if isinstance(value, dict):
                score = value.get("score")
            else:
                score = value
            if isinstance(score, (int, float)):
                values.append(float(score))
        aggregate[key] = round(sum(values) / len(values), 2) if values else None
    return aggregate


def build_resume_interview_summary(question_results, profile):
    if not question_results:
        return {
            "overall_score": 0.0,
            "section_scores": {},
            "risk_flags": [],
            "top_priorities": [],
            "top_recommendations": [],
            "strengths": [],
            "improvement_summary": "No responses were provided.",
            "questions_answered": 0,
            "profile": profile,
        }

    overall_scores = [result["scores"]["overall"] for result in question_results]
    interview_scores = [
        result["scores"].get("overall_interview", result["scores"]["overall"])
        for result in question_results
    ]
    section_scores = _aggregate_score_blocks([result["scores"] for result in question_results])

    all_risks = []
    all_recommendations = []
    all_priorities = []
    all_feedback = []
    for result in question_results:
        all_risks.extend(result.get("risks", []))
        all_recommendations.extend(result.get("recommendations", []))
        all_priorities.extend(result.get("priorities", []))
        feedback = result.get("candidate_overview", {}).get("mistakes", [])
        all_feedback.extend(feedback)

    risk_counter = Counter([risk.get("risk", "Unknown") for risk in all_risks])
    top_risks = [name for name, _ in risk_counter.most_common(5)]

    rec_counter = Counter(all_recommendations)
    priority_counter = Counter(all_priorities)
    top_recommendations = [text for text, _ in rec_counter.most_common(5)]
    top_priorities = [text for text, _ in priority_counter.most_common(3)]

    strengths = []
    if section_scores.get("speech", 0) and section_scores["speech"] >= 7:
        strengths.append("Strong communication flow and speech clarity.")
    if section_scores.get("professional", 0) and section_scores["professional"] >= 7:
        strengths.append("Professional tone is appropriate for recruiter expectations.")
    if section_scores.get("content", 0) and section_scores["content"] >= 7:
        strengths.append("Content quality shows good structure and impact orientation.")
    if not strengths:
        strengths.append("Consistent interview participation across all questions.")

    summary_line = (
        f"Average interview score: {_safe_average(interview_scores)}/10 across "
        f"{len(question_results)} resume-driven questions."
    )
    if top_priorities:
        summary_line += f" Priority focus: {', '.join(top_priorities)}."
    if top_risks:
        summary_line += f" Risk warnings: {', '.join(top_risks)}."

    return {
        "overall_score": _safe_average(overall_scores),
        "overall_interview_score": _safe_average(interview_scores),
        "section_scores": section_scores,
        "risk_flags": top_risks,
        "top_priorities": top_priorities,
        "top_recommendations": top_recommendations,
        "strengths": strengths,
        "improvement_summary": summary_line,
        "questions_answered": len(question_results),
        "raw_feedback_count": len(all_feedback),
        "profile": profile,
    }
