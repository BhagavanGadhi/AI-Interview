from dataclasses import asdict

from engines.speech_engine import analyze_speech
from engines.language_engine import analyze_language
from engines.content_engine import analyze_content
from engines.behavioral_engine import analyze_behavior
from engines.professional_engine import analyze_professional
from engines.master_scoring_engine import calculate_overall_score
from engines.multimodal_scoring_engine import calculate_interview_overall_score
from audio.confidence_engine import analyze_voice_confidence

from feedback.feedback_engine import generate_feedback
from reports.report_generator import generate_json_report
from reports.benchmark_engine import update_benchmark_history

from core.session_manager import create_session_metadata, finalize_session
from intelligence.intelligence_layer import build_intelligence_package
from intelligence.answer_engine import generate_ai_best_answer
from intelligence.dataset_coverage import generate_dataset_coverage
from intelligence.candidate_overview_engine import build_candidate_overview
from nlp.grammar_engine import generate_corrections
from video_module.video_engine import analyze_video_interview


class AnalysisError(Exception):
    pass


def _validate_text(text):
    if text is None:
        raise AnalysisError("Transcript is missing.")
    if not str(text).strip():
        raise AnalysisError("Transcript is empty.")


def run_full_analysis(
    text,
    audio_duration=0,
    audio_path=None,
    video_path=None,
    interview_question=None,
    candidate_id=None,
    job_role="Software Engineer",
    experience_level="Fresher",
    interview_type="Technical",
    job_description=None,
    required_skills=None,
):
    _validate_text(text)

    metadata = create_session_metadata(
        text=text,
        audio_duration=audio_duration,
        job_role=job_role,
        experience_level=experience_level,
        interview_type=interview_type,
        candidate_id=candidate_id,
    )

    try:
        speech = analyze_speech(text, audio_path=audio_path)
        language = analyze_language(text)
    except Exception as exc:
        raise AnalysisError(f"Failed in speech/language analysis: {exc}") from exc

    if not job_description:
        job_description = (
            f"{experience_level} candidate interviewing for a {job_role} role "
            f"in a {interview_type} interview."
        )

    inferred_question = interview_question
    if not inferred_question:
        lowered = text.lower()
        if "why should we hire" in lowered:
            inferred_question = "Why should we hire you?"
        elif "project" in lowered or "built" in lowered or "implemented" in lowered:
            inferred_question = "Tell me about a project you worked on."
        elif "conflict" in lowered or "team" in lowered:
            inferred_question = "Describe a challenging team situation."
        else:
            inferred_question = "General introduction and technical background."

    try:
        content = analyze_content(
            text,
            job_description=f"{job_description}\nInterview question: {inferred_question}",
            required_skills=required_skills,
        )
        behavior = analyze_behavior(text)
        professional = analyze_professional(text)
    except Exception as exc:
        raise AnalysisError(f"Failed in content/behavior/professional analysis: {exc}") from exc

    try:
        master = calculate_overall_score(
            speech,
            language,
            content,
            behavior,
            professional,
        )
    except Exception as exc:
        raise AnalysisError(f"Master scoring failed: {exc}") from exc

    benchmark_data = update_benchmark_history(
        score=master.overall_score,
        session_id=metadata["session_id"],
    )

    intelligence = build_intelligence_package(
        master,
        speech,
        language,
        content,
        behavior,
        professional,
        transcript=text,
    )

    feedback = generate_feedback(
        master,
        speech,
        language,
        content,
        behavior,
        professional,
        grammar_corrections=generate_corrections(text),
    )
    dataset_coverage = generate_dataset_coverage(text)

    metadata = finalize_session(metadata)

    voice_confidence = analyze_voice_confidence(audio_path)
    confidence = {
        "rms_variance": voice_confidence.rms_variance,
        "pitch_variance": voice_confidence.pitch_variance,
        "speaking_rate": voice_confidence.speaking_rate,
        "silence_ratio": voice_confidence.silence_ratio,
        "hesitation_duration": voice_confidence.hesitation_duration,
        "voice_confidence_score": voice_confidence.score,
    }
    semantic = {
        "relevance_score": content.relevance_score,
        "topic_deviation": content.meta.get("topic_deviation", "Low"),
        "skill_match_ratio": content.meta.get("skill_match_ratio", 0),
        "matched_skills": content.meta.get("matched_skills", []),
        "interview_question": inferred_question,
    }
    ai_best_answer = generate_ai_best_answer(
        inferred_question,
        context={
            "job_role": job_role,
            "experience_level": experience_level,
            "interview_type": interview_type,
            "required_skills": required_skills or [],
        },
    )

    video_result = analyze_video_interview(video_path) if video_path else None
    interview_overall_score = calculate_interview_overall_score(
        audio_overall_score=master.overall_score,
        video_score=(video_result.score if video_result else None),
    )

    report_payload = generate_json_report(
        session_meta=metadata,
        master=master,
        speech=speech,
        language=language,
        content=content,
        behavior=behavior,
        professional=professional,
        confidence=confidence,
        semantic=semantic,
        video=video_result,
        interview_overall_score=interview_overall_score,
        risks=intelligence["risks"],
        explanations=intelligence["explanations"],
        recommendations=intelligence["recommendations"],
        priorities=intelligence["priorities"],
        benchmark=benchmark_data,
        recruiter_summary=intelligence["recruiter_summary"],
        llm_explanations=intelligence["llm_explanations"],
        candidate_summary=intelligence["candidate_summary"],
        candidate_overview=build_candidate_overview(
            overall_score=master.overall_score,
            feedback=feedback,
            llm_explanations=intelligence["llm_explanations"],
            recommendations=intelligence["recommendations"],
            priorities=intelligence["priorities"],
        ),
        ai_best_answer=ai_best_answer,
        dataset_coverage=dataset_coverage,
        feedback=feedback,
    )

    return {
        "session_metadata": metadata,
        "scores": report_payload["scores"],
        "video": (asdict(video_result) if video_result else None),
        "interview_overall_score": interview_overall_score,
        "risks": intelligence["risks"],
        "explanations": intelligence["explanations"],
        "recommendations": intelligence["recommendations"],
        "priorities": intelligence["priorities"],
        "llm_explanations": intelligence["llm_explanations"],
        "section_wise_insights": feedback.get("section_wise_insights", {}),
        "dataset_coverage": dataset_coverage,
        "benchmark": benchmark_data,
        "recruiter_summary": intelligence["recruiter_summary"],
        "candidate_summary": intelligence["candidate_summary"],
        "candidate_overview": report_payload.get("candidate_overview", {}),
        "ai_best_answer": ai_best_answer,
        "feedback": feedback,
        "master": master,
        "analysis_objects": {
            "speech": asdict(speech),
            "language": asdict(language),
            "content": asdict(content),
            "behavior": asdict(behavior),
            "professional": asdict(professional),
        },
    }
