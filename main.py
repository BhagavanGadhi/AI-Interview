import argparse
import json

from analyzer.speech_to_text import load_whisper_model, transcribe_audio_with_metadata
from core.pipeline import AnalysisError, run_full_analysis


def _load_profile():
    profile_path = "data/job_profiles/software_engineer_online_example.json"
    with open(profile_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def main():
    parser = argparse.ArgumentParser(description="AI Interview Intelligence Platform CLI")
    parser.add_argument("--audio-path", type=str, default=None, help="Audio file path for transcription")
    parser.add_argument("--text", type=str, default=None, help="Direct transcript text input")
    args = parser.parse_args()

    profile = _load_profile()

    transcript = (args.text or "").strip()
    duration_seconds = 0.0
    audio_path = None

    if args.audio_path:
        audio_path = args.audio_path
        model = load_whisper_model()
        print("Transcribing audio from runtime input...")
        transcript_payload = transcribe_audio_with_metadata(model, audio_path)
        transcript = transcript_payload["transcript"] if not transcript else transcript
        duration_seconds = transcript_payload["duration_seconds"]

    if not transcript:
        print("No transcript provided.")
        print("Use one of:")
        print("  python main.py --text \"your interview answer\"")
        print("  python main.py --audio-path path/to/file.m4a")
        return

    print("\nRunning full intelligence analysis...\n")

    try:
        results = run_full_analysis(
            text=transcript,
            audio_duration=duration_seconds,
            audio_path=audio_path,
            video_path=None,
            interview_question=profile.get("interview_question"),
            candidate_id=profile.get("candidate_id"),
            job_role=profile.get("job_role", "Software Engineer"),
            experience_level=profile.get("experience_level", "Fresher"),
            interview_type=profile.get("interview_type", "Technical"),
            job_description=profile.get("job_description"),
            required_skills=profile.get("required_skills", []),
        )
    except AnalysisError as exc:
        print(f"Analysis failed: {exc}")
        return

    scores = results["scores"]
    print("========== FINAL SCORES ==========")
    print("Overall Score:", scores["overall"])
    print("Overall Interview Score (Audio+Video):", scores.get("overall_interview", scores["overall"]))
    print("Speech Score:", scores["speech"]["score"])
    print("Language Score:", scores["language"]["score"])
    print("Content Score:", scores["content"]["score"])
    print("Behavioral Score:", scores["behavior"]["score"])
    print("Professional Score:", scores["professional"]["score"])
    if scores.get("video"):
        print("Video Score:", scores["video"]["score"])

    print("\n========== RECRUITER SUMMARY ==========\n")
    print(results["recruiter_summary"])


if __name__ == "__main__":
    main()
