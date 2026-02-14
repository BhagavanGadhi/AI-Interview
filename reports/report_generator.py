import json
from dataclasses import asdict, is_dataclass
from datetime import datetime


def _to_dict(value):
    if is_dataclass(value):
        return asdict(value)
    return value


def generate_json_report(
    session_meta,
    master,
    speech,
    language,
    content,
    behavior,
    professional,
    confidence,
    semantic,
    video,
    interview_overall_score,
    risks,
    explanations,
    recommendations,
    priorities,
    benchmark,
    recruiter_summary,
    llm_explanations=None,
    dataset_coverage=None,
    feedback=None,
    candidate_summary=None,
    candidate_overview=None,
    ai_best_answer=None,
):
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "session_metadata": session_meta,
        "scores": {
            "speech": _to_dict(speech),
            "language": _to_dict(language),
            "content": _to_dict(content),
            "behavior": _to_dict(behavior),
            "professional": _to_dict(professional),
            "confidence": confidence,
            "semantic": semantic,
            "video": _to_dict(video) if video is not None else None,
            "overall": master.overall_score,
            "overall_interview": interview_overall_score,
        },
        "risks": risks,
        "explanations": explanations,
        "recommendations": recommendations,
        "priorities": priorities,
        "section_wise_insights": (feedback or {}).get("section_wise_insights", {}),
        "llm_explanations": llm_explanations,
        "dataset_coverage": dataset_coverage,
        "benchmark": benchmark,
        "recruiter_summary": recruiter_summary,
        "candidate_summary": candidate_summary,
        "candidate_overview": candidate_overview,
        "ai_best_answer": ai_best_answer,
        "feedback": feedback,
    }

    latest_path = "reports/final_report.json"
    dated_path = f"reports/final_report_{timestamp}.json"
    with open(latest_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=4)
    with open(dated_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=4)

    return report
