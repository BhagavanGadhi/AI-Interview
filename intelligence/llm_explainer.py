import os
import json
from pathlib import Path

try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None


def _load_env():
    if load_dotenv is None:
        return
    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env")


def _build_prompt(transcript, scores, risks, priorities):
    return (
        "You are an interview coach. Explain candidate mistakes clearly.\n"
        "Return strict JSON with keys: mistakes, strengths, action_plan.\n"
        "Each mistake item must include: section, mistake, why_it_hurts, fix, example.\n\n"
        f"Transcript:\n{transcript}\n\n"
        f"Scores:\n{json.dumps(scores, indent=2)}\n\n"
        f"Risks:\n{json.dumps(risks, indent=2)}\n\n"
        f"Priorities:\n{json.dumps(priorities, indent=2)}\n"
    )


def _fallback_payload(risks, priorities):
    return {
        "mistakes": [
            {
                "section": "content",
                "mistake": "Answers are not fully structured around STAR.",
                "why_it_hurts": "Recruiters cannot measure problem-solving depth quickly.",
                "fix": "Use Situation -> Task -> Action -> Result for each major answer.",
                "example": "In internship I optimized DB indexes and reduced query latency by 35%."
            }
        ] if risks else [],
        "strengths": [
            "Good baseline communication clarity.",
            "Scoring pipeline generated consistent section-wise metrics."
        ],
        "action_plan": [
            f"Focus on: {', '.join(priorities[:3])}" if priorities else "Practice role-aligned mock interviews.",
            "Quantify impact with numbers in every project answer.",
            "Use job-description keywords while explaining your work."
        ],
        "provider": "rule_fallback"
    }


def generate_llm_mistake_explanations(transcript, scores, risks, priorities):
    _load_env()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _fallback_payload(risks, priorities)

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        prompt = _build_prompt(transcript, scores, risks, priorities)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            input=prompt,
            temperature=0.2,
        )
        text = (response.output_text or "").strip()
        data = json.loads(text)
        data["provider"] = "openai"
        return data
    except Exception:
        return _fallback_payload(risks, priorities)
