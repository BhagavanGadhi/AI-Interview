from intelligence.explanation_engine import generate_explanations
from intelligence.risk_detector import detect_risks
from intelligence.priority_engine import generate_priorities
from intelligence.recommendation_engine import generate_recommendations
from intelligence.summary_engine import (
    generate_recruiter_summary,
    generate_candidate_summary,
)
from intelligence.llm_explainer import generate_llm_mistake_explanations


def build_intelligence_package(
    master,
    speech,
    language,
    content,
    behavior,
    professional,
    transcript=None,
):
    explanations = generate_explanations(
        master, speech, language, content, behavior, professional
    )
    semantic = {
        "relevance_score": content.relevance_score,
        "topic_deviation": content.meta.get("topic_deviation", "Low"),
    }
    risks = detect_risks(language, behavior, content)
    priorities = generate_priorities(
        master,
        language,
        content,
        behavior,
        speech=speech,
        professional=professional,
        semantic=semantic,
    )
    recommendations = generate_recommendations(priorities)
    recruiter_summary = generate_recruiter_summary(master, risks)
    candidate_summary = generate_candidate_summary(priorities, recommendations)
    llm_explanations = generate_llm_mistake_explanations(
        transcript or "",
        {
            "overall": master.overall_score,
            "speech": speech.score,
            "language": language.score,
            "content": content.score,
            "behavior": behavior.score,
            "professional": professional.score,
        },
        risks,
        priorities,
    )

    return {
        "explanations": explanations,
        "risks": risks,
        "priorities": priorities,
        "recommendations": recommendations,
        "recruiter_summary": recruiter_summary,
        "candidate_summary": candidate_summary,
        "llm_explanations": llm_explanations,
    }
