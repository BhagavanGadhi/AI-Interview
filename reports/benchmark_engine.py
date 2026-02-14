import json
import os
from datetime import datetime


BENCHMARK_FILE = "reports/benchmark_data.json"
INDUSTRY_BASELINE_SCORE = 7.0
BENCHMARK_VERSION = "2.0.0"


def _safe_read():
    if not os.path.exists(BENCHMARK_FILE):
        return {"version": BENCHMARK_VERSION, "sessions": []}

    try:
        with open(BENCHMARK_FILE, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except Exception:
        return {"version": BENCHMARK_VERSION, "sessions": []}

    if "sessions" not in payload:
        scores = payload.get("scores", [])
        payload = {
            "version": BENCHMARK_VERSION,
            "sessions": [
                {"score": float(value), "timestamp": None, "session_id": None}
                for value in scores
            ],
        }
    return payload


def _growth_trend(scores):
    if len(scores) < 2:
        return "insufficient_data"
    if scores[-1] > scores[0]:
        return "upward"
    if scores[-1] < scores[0]:
        return "downward"
    return "stable"


def _trajectory(scores, window=3):
    if len(scores) < 2:
        return 0.0
    recent = scores[-window:]
    if len(recent) < 2:
        return 0.0
    return round(recent[-1] - recent[0], 2)


def update_benchmark_history(score, session_id=None):
    payload = _safe_read()
    sessions = payload["sessions"]
    sessions.append(
        {
            "score": float(score),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "session_id": session_id,
        }
    )
    payload["version"] = BENCHMARK_VERSION

    with open(BENCHMARK_FILE, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)

    scores = [item["score"] for item in sessions]
    average = sum(scores) / len(scores)
    percentile = sum(1 for value in scores if value <= score) / len(scores) * 100
    baseline_delta = round(float(score) - INDUSTRY_BASELINE_SCORE, 2)

    if baseline_delta > 0:
        baseline_comparison = f"+{baseline_delta} vs industry baseline"
    elif baseline_delta < 0:
        baseline_comparison = f"{baseline_delta} vs industry baseline"
    else:
        baseline_comparison = "at industry baseline"

    return {
        "benchmark_version": BENCHMARK_VERSION,
        "average_score": round(average, 2),
        "percentile": round(percentile, 2),
        "total_sessions": len(scores),
        "growth_trend": _growth_trend(scores),
        "improvement_trajectory": _trajectory(scores),
        "industry_baseline_score": INDUSTRY_BASELINE_SCORE,
        "industry_baseline_comparison": baseline_comparison,
    }
