import os
os.environ.setdefault("CTRANSLATE2_VERBOSE", "0")

from sentence_transformers import SentenceTransformer, util
import io
import logging
from contextlib import redirect_stdout, redirect_stderr

_MODEL = None


def _get_model():
    global _MODEL
    if _MODEL is None:
        logging.getLogger("sentence_transformers").setLevel(logging.ERROR)
        logging.getLogger("huggingface_hub").setLevel(logging.ERROR)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            _MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    return _MODEL


def analyze_semantic_relevance(answer, job_description):

    if not job_description or not job_description.strip():
        job_description = "General software engineering interview response."

    model = _get_model()
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        answer_embedding = model.encode(answer, convert_to_tensor=True)
        jd_embedding = model.encode(job_description, convert_to_tensor=True)

    similarity = util.pytorch_cos_sim(answer_embedding, jd_embedding)
    score = float(similarity[0][0])

    relevance_score = round(max(0.0, min(10.0, score * 10)), 2)

    deviation = "High" if relevance_score < 4 else "Low"

    return {
        "relevance_score": relevance_score,
        "topic_deviation": deviation
    }
