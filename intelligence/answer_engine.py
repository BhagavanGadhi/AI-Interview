import json
import os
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


def _style_instruction(style):
    styles = {
        "short": "Answer in 3-5 lines with direct impact.",
        "detailed": "Answer with STAR depth, architecture/decision context, and quantified outcomes.",
        "hr": "Answer with teamwork, ownership, communication, and business impact focus.",
        "technical": "Answer with technical depth: design choices, trade-offs, and measurable performance.",
        "leadership": "Answer with leadership behavior: decision making, mentoring, conflict handling, accountability.",
    }
    return styles.get((style or "short").lower(), styles["short"])


def _fallback_answer(question, context=None, style="short"):
    question = (question or "").strip()
    context = context or {}
    role = context.get("target_role") or context.get("job_role") or "the role"
    skills = context.get("skills") or context.get("required_skills") or []
    skill_line = ", ".join(skills[:5]) if skills else "role-relevant technical and communication skills"

    answer = (
        f"For this question, I would answer with a clear STAR structure. "
        f"I am targeting {role}, and I focus on measurable impact using {skill_line}. "
        "I describe the situation briefly, explain my actions with ownership, "
        "and end with quantifiable results and learning."
    )
    if style == "detailed":
        answer += (
            " I also explain technical trade-offs, constraints, alternatives considered, "
            "and why the final decision improved reliability, performance, or cost."
        )
    if style in {"hr", "leadership"}:
        answer += (
            " I highlight cross-team collaboration, stakeholder communication, and ownership under pressure."
        )
    if style == "technical":
        answer += " I include architecture components, bottlenecks, optimization strategy, and metrics."
    if style == "short":
        answer += " I keep the response concise, confident, and aligned to job requirements."

    return {
        "question": question,
        "style": style,
        "best_answer": answer,
        "follow_up_points": [
            "Add one real project example with numbers.",
            "Mention trade-offs and why your decision was correct.",
            "Close with role alignment and business impact.",
        ],
        "provider": "rule_fallback",
    }


def generate_ai_best_answer(question, context=None, style="short"):
    _load_env()
    question = (question or "").strip()
    if not question:
        return _fallback_answer(question, context=context, style=style)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _fallback_answer(question, context=context, style=style)

    prompt = (
        "You are an expert interview coach. Generate a high-quality interview answer.\n"
        "Return strict JSON with keys: question, best_answer, follow_up_points.\n"
        "best_answer must be concise but strong, professional, and realistic.\n"
        "follow_up_points must be an array of 3 short bullets.\n\n"
        f"Style objective: {_style_instruction(style)}\n"
        f"Question: {question}\n"
        f"Context: {json.dumps(context or {}, ensure_ascii=True)}\n"
    )

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            input=prompt,
            temperature=0.3,
        )
        payload = json.loads((response.output_text or "").strip())
        payload["provider"] = "openai"
        payload["style"] = style
        if "question" not in payload:
            payload["question"] = question
        return payload
    except Exception:
        return _fallback_answer(question, context=context, style=style)
