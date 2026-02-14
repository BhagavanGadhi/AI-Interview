from dataclasses import dataclass
from typing import Dict, List


# ---------------- SPEECH ----------------
@dataclass
class SpeechResult:
    score: float
    filler_density: float
    filler_count: int
    repetition_ratio: float
    bigram_repetition: float
    trigram_repetition: float
    pause_score: float
    clarity_score: float
    confidence_score: float



# ---------------- LANGUAGE ----------------

@dataclass
class LanguageResult:
    score: float
    grammar_score: float
    complexity_score: float
    avg_sentence_length: float
    passive_count: int
    readability_score: float
    grammar_errors: int


# ---------------- CONTENT ----------------

@dataclass
class ContentResult:
    score: float
    vocabulary_ratio: float
    technical_word_count: int
    star_score: float
    logical_flow_score: float
    repetition_penalty: float
    achievement_count: int
    depth_score: float
    relevance_score: float
    meta: Dict


# ---------------- BEHAVIORAL ----------------

@dataclass
class BehavioralResult:
    score: float
    confidence_score: float
    ownership_score: float
    impact_score: float
    weak_confidence_phrases: int
    blame_phrases: int
    negative_tone_count: int
    achievement_count: int
    meta: Dict


# ---------------- PROFESSIONAL ----------------

@dataclass
class ProfessionalResult:
    score: float
    slang_count: int
    informal_count: int
    professional_word_count: int
    technical_word_count: int


# ---------------- MASTER ----------------

@dataclass
class MasterEvaluationResult:
    overall_score: float
    speech_score: float
    language_score: float
    content_score: float
    behavioral_score: float
    professional_score: float
    benchmark_percentile: float


# ---------------- BENCHMARK ----------------

@dataclass
class BenchmarkResult:
    benchmark_version: str
    average_score: float
    percentile: float
    total_sessions: int
    growth_trend: str
    improvement_trajectory: float
    industry_baseline_score: float
    industry_baseline_comparison: str


# ---------------- VIDEO ----------------

@dataclass
class VideoResult:
    score: float
    eye_contact_score: float
    posture_score: float
    facial_expression_score: float
    gesture_score: float
    head_stability_score: float
    frame_coverage: float
    meta: Dict
