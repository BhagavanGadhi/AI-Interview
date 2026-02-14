from analyzer.speech_metrics import analyze_filler_words
from analyzer.language_metrics import analyze_sentence_structure
from analyzer.content_metrics import analyze_content_quality
from analyzer.behavioral_metrics import analyze_behavioral_patterns
from analyzer.speech_metrics import load_filler_words


def evaluate_speech(text):

    # Load filler data
    filler_words = load_filler_words()

    # --- Speech Metrics ---
    filler_analysis = analyze_filler_words(text, filler_words)

    # --- Language Metrics ---
    sentence_analysis = analyze_sentence_structure(text)

    # --- Content Metrics ---
    content_analysis = analyze_content_quality(text)

    # --- Behavioral Metrics ---
    behavioral_analysis = analyze_behavioral_patterns(text)

    # =========================
    # FINAL SCORING LOGIC
    # =========================

    speech_score = (
        (10 - filler_analysis["filler_density_percent"] / 10) * 0.5 +
        sentence_analysis["sentence_structure_score"] * 0.5
    )

    final_score = (
        speech_score * 0.3 +
        content_analysis["content_score"] * 0.3 +
        behavioral_analysis["behavioral_score"] * 0.4
    )

    return {
        "overall_score": round(final_score, 2),
        "speech_score": round(speech_score, 2),
        "content_score": content_analysis["content_score"],
        "behavioral_score": behavioral_analysis["behavioral_score"],
        "filler_analysis": filler_analysis,
        "sentence_analysis": sentence_analysis,
        "content_analysis": content_analysis,
        "behavioral_analysis": behavioral_analysis
    }
