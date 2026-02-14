def _insight(status, issue, correction):
    return {
        "status": status,
        "issue": issue,
        "correction": correction,
    }


def generate_feedback(
    master,
    speech,
    language,
    content,
    behavior,
    professional,
    grammar_corrections=None,
):
    feedback = {
        "strengths": [],
        "improvement_areas": [],
        "risk_flags": [],
        "priority_actions": [],
        "professional_recommendations": [],
        "section_wise_insights": {},
        "grammar_corrections": grammar_corrections or {},
    }

    section_wise = {}

    # Speech insights
    speech_issues = []
    if speech.filler_density > 6:
        speech_issues.append(_insight(
            "needs_improvement",
            f"Filler density is {speech.filler_density}.",
            "Replace fillers with short pauses and slower pacing."
        ))
    if speech.pause_score < 6:
        speech_issues.append(_insight(
            "needs_improvement",
            f"Pause control score is {speech.pause_score}.",
            "Use sentence-level pauses to improve flow and breathing rhythm."
        ))
    if speech.clarity_score < 7:
        speech_issues.append(_insight(
            "needs_improvement",
            f"Clarity score is {speech.clarity_score}.",
            "Use shorter sentences and clearer articulation of key points."
        ))
    if not speech_issues:
        speech_issues.append(_insight(
            "good",
            "Speech delivery is stable.",
            "Maintain clarity and pacing in longer responses."
        ))
    section_wise["speech"] = speech_issues

    # Language insights
    language_issues = []
    if language.grammar_errors > 0:
        language_issues.append(_insight(
            "needs_improvement",
            f"{language.grammar_errors} grammar errors detected.",
            "Practice concise grammar-safe sentence structures."
        ))
        if grammar_corrections and grammar_corrections.get("corrections"):
            language_issues.append(_insight(
                "needs_improvement",
                "Correction suggestions are available.",
                "Review grammar correction suggestions and practice corrected phrasing."
            ))
    if language.readability_score < 7:
        language_issues.append(_insight(
            "needs_improvement",
            f"Readability score is {language.readability_score}.",
            "Use direct wording and avoid overly long clauses."
        ))
    if language.avg_sentence_length < 8:
        language_issues.append(_insight(
            "needs_improvement",
            f"Average sentence length is {language.avg_sentence_length}.",
            "Expand technical explanations with context and outcomes."
        ))
    if not language_issues:
        language_issues.append(_insight(
            "good",
            "Language quality is recruiter-friendly.",
            "Keep grammar and clarity consistent under pressure."
        ))
    section_wise["language"] = language_issues

    # Content insights
    content_issues = []
    if content.star_score < 5:
        content_issues.append(_insight(
            "needs_improvement",
            f"STAR score is {content.star_score}.",
            "Use Situation -> Task -> Action -> Result in each major answer."
        ))
    if content.achievement_count == 0:
        content_issues.append(_insight(
            "needs_improvement",
            "No quantified achievements detected.",
            "Add measurable outcomes (%, latency, throughput, bug reduction)."
        ))
    if content.relevance_score < 6:
        content_issues.append(_insight(
            "needs_improvement",
            f"Topic relevance score is {content.relevance_score}.",
            "Map your response to JD skills and role responsibilities."
        ))
    if not content_issues:
        content_issues.append(_insight(
            "good",
            "Content quality is structured and relevant.",
            "Keep emphasizing measurable business impact."
        ))
    section_wise["content"] = content_issues

    # Behavioral insights
    behavior_issues = []
    if behavior.weak_confidence_phrases > 3:
        behavior_issues.append(_insight(
            "needs_improvement",
            f"{behavior.weak_confidence_phrases} weak-confidence phrases found.",
            "Use assertive ownership language tied to outcomes."
        ))
    if behavior.blame_phrases > 0:
        behavior_issues.append(_insight(
            "needs_improvement",
            f"{behavior.blame_phrases} blame-oriented phrases detected.",
            "Focus on responsibility and corrective action."
        ))
    if behavior.negative_tone_count > 3:
        behavior_issues.append(_insight(
            "needs_improvement",
            f"Negative tone count is {behavior.negative_tone_count}.",
            "Reframe problems into problem-solving narratives."
        ))
    if not behavior_issues:
        behavior_issues.append(_insight(
            "good",
            "Behavioral signals indicate ownership and confidence.",
            "Preserve this tone in difficult scenario questions."
        ))
    section_wise["behavior"] = behavior_issues

    # Professional insights
    professional_issues = []
    if professional.slang_count > 0:
        professional_issues.append(_insight(
            "needs_improvement",
            f"{professional.slang_count} slang usages detected.",
            "Replace informal wording with role-specific formal terminology."
        ))
    if professional.informal_count > 0:
        professional_issues.append(_insight(
            "needs_improvement",
            f"{professional.informal_count} informal phrases detected.",
            "Use precise professional phrasing in every answer."
        ))
    if not professional_issues:
        professional_issues.append(_insight(
            "good",
            "Professional tone is acceptable.",
            "Continue using concise and formal communication."
        ))
    section_wise["professional"] = professional_issues

    # High-level feedback synthesis
    if behavior.score > 8:
        feedback["strengths"].append("Strong confidence and ownership.")
    if speech.clarity_score > 8:
        feedback["strengths"].append("Clear and articulate speech delivery.")
    if content.depth_score > 7:
        feedback["strengths"].append("Good technical depth.")

    for section, items in section_wise.items():
        for item in items:
            if item["status"] == "needs_improvement":
                feedback["improvement_areas"].append(f"{section.title()}: {item['issue']}")

    if speech.filler_density > 10:
        feedback["risk_flags"].append("High filler word usage.")
    if language.grammar_errors > 5:
        feedback["risk_flags"].append("Grammar issues may impact perception.")
    if behavior.weak_confidence_phrases > 3:
        feedback["risk_flags"].append("Low confidence phrases detected.")
    if content.relevance_score < 5:
        feedback["risk_flags"].append("Low topic relevance to target role.")

    feedback["priority_actions"].append("Reduce filler words and improve pause control.")
    feedback["priority_actions"].append("Structure answers using STAR with measurable outcomes.")
    feedback["priority_actions"].append("Align each response to job description skills.")

    feedback["professional_recommendations"].append(
        "Practice mock interviews with timed structured responses and rubric-based review."
    )
    feedback["professional_recommendations"].append(
        "Maintain ownership language and quantify impact in every project answer."
    )

    feedback["section_wise_insights"] = section_wise
    return feedback
