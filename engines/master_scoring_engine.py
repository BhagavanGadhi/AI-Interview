from core.schema import MasterEvaluationResult

WEIGHTS = {
    "speech": 0.2,
    "language": 0.2,
    "content": 0.25,
    "behavioral": 0.2,
    "professional": 0.15
}


def calculate_overall_score(speech, language, content, behavior, professional):

    overall = round(
        (speech.score * WEIGHTS["speech"]) +
        (language.score * WEIGHTS["language"]) +
        (content.score * WEIGHTS["content"]) +
        (behavior.score * WEIGHTS["behavioral"]) +
        (professional.score * WEIGHTS["professional"]),
        2
    )

    benchmark = calculate_benchmark_percentile(overall)

    return MasterEvaluationResult(
        overall_score=overall,
        speech_score=speech.score,
        language_score=language.score,
        content_score=content.score,
        behavioral_score=behavior.score,
        professional_score=professional.score,
        benchmark_percentile=benchmark
    )


def calculate_benchmark_percentile(score):
    if score >= 8.5:
        return 90
    elif score >= 7.5:
        return 75
    elif score >= 6.5:
        return 60
    elif score >= 5.5:
        return 40
    else:
        return 20
