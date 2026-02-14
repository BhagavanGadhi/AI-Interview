# System Architecture

## End-to-End Flow
1. `main.py`
2. `analyzer/speech_to_text.py`
   - Model load
   - Audio transcription
   - Duration extraction
3. `core/session_manager.py`
   - Session metadata + versions + VCS metadata
4. `core/pipeline.py`
   - Orchestrates all analysis engines
5. `engines/*`
   - Section-wise metrics and scores
6. `intelligence/*`
   - Explanations, risks, priorities, recommendations, summaries
7. `reports/benchmark_engine.py`
   - History, percentile, growth trend, trajectory, baseline comparison
8. `reports/report_generator.py`
   - Structured recruiter-grade JSON report

## Engines and Core Metrics

### Speech
- Filler words
- Filler density
- Repetition ratio
- Bigram repetition
- Trigram repetition
- Pause score
- Clarity score

### Confidence (Audio)
- RMS variance
- Pitch variance
- Silence ratio
- Speaking rate
- Hesitation duration
- Confidence score

### Language
- Grammar errors
- Grammar score
- Complexity score
- Sentence length
- Passive voice count
- Readability score

### Semantic
- JD similarity score
- Topic deviation
- Skill match ratio
- Matched skills

### Content
- STAR score
- Achievement count
- Logical flow score
- Technical density
- Depth score
- Vocabulary ratio

### Behavioral
- Ownership score
- Weak confidence phrase count
- Blame phrase count
- Negative tone count
- Impact score

### Professional
- Slang count
- Informal phrase count
- Professional tone score

## Intelligence Layer
- `explanation_engine.py`: rule-driven AI-style explanations
- `risk_detector.py`: contradiction, negativity, blame, confidence, depth risks
- `priority_engine.py`: top 3 lowest-impact areas
- `recommendation_engine.py`: actionable improvement roadmap
- `summary_engine.py`: recruiter and candidate summaries

## Reliability and Error Handling
- Missing file checks in transcription layer
- Empty transcript validation in pipeline
- Exception wrapping with `AnalysisError`
- Safe fallback behavior in audio confidence engine

## Extensibility
- Add video analytics in `video_module/`
- Add new engines without changing pipeline contract
- Add custom score weights through config in next iteration
