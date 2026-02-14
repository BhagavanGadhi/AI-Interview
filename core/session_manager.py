import uuid
import time
import subprocess
from pathlib import Path
from datetime import datetime

MODEL_VERSION = "whisper-base+minilm-l6-v2"
SCORING_VERSION = "3.0.0"
BENCHMARK_VERSION = "2.0.0"


def _get_vcs_metadata():
    project_root = Path(__file__).resolve().parents[1]
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        short_commit = commit[:8]
    except Exception:
        commit = "unavailable"
        short_commit = "unavailable"

    return {
        "git_commit": commit,
        "git_commit_short": short_commit,
    }


def create_session_metadata(
    text,
    audio_duration,
    job_role,
    experience_level,
    interview_type,
    candidate_id=None,
):
    start_time = time.time()

    metadata = {
        "candidate_id": candidate_id or str(uuid.uuid4()),
        "session_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "job_role": job_role,
        "experience_level": experience_level,
        "interview_type": interview_type,
        "transcript_length": len(text.split()),
        "audio_duration": round(float(audio_duration or 0), 2),
        "audio_duration_seconds": round(float(audio_duration or 0), 2),
        "model_version": MODEL_VERSION,
        "scoring_algorithm_version": SCORING_VERSION,
        "benchmark_version": BENCHMARK_VERSION,
        "processing_start_time": start_time,
        "vcs_metadata": _get_vcs_metadata(),
    }

    return metadata


def finalize_session(metadata):
    metadata["processing_end_time"] = time.time()
    metadata["processing_time_seconds"] = round(
        metadata["processing_end_time"] - metadata["processing_start_time"],
        2,
    )
    return metadata
