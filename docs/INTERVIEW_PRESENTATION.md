# Interview Presentation Deck (Talking Script)

## Slide 1: Problem
- Interview evaluation is inconsistent and subjective.
- Recruiters need structured, evidence-based candidate signals.

## Slide 2: Product Vision
- Built a modular AI Interview Intelligence Platform.
- Converts raw audio interviews into recruiter-ready intelligence reports.

## Slide 3: Pipeline
- Audio input -> Whisper transcription
- Multi-engine analysis (speech, language, content, behavior, professional, confidence, semantic)
- Master scoring + intelligence layer
- JSON report + benchmark tracking

## Slide 4: Metrics Depth
- Covers fluency, grammar, clarity, sentence flow, vocabulary, tone, relevance, risks.
- Uses rule-driven explainability for actionable outputs.

## Slide 5: Intelligence Layer
- Explanation engine: `metric -> issue -> impact -> fix -> example`
- Risk detector: contradiction, negativity, blame, low depth
- Priority engine: Top 3 areas
- Recommendation engine: corrective roadmap
- Recruiter summary + candidate improvement plan

## Slide 6: Output Quality
- Section-wise scores
- Overall score
- Risk warnings
- Recommendations
- Priority areas
- Benchmark percentile and trend
- Session metadata and model/version tracking

## Slide 7: Engineering Design
- Modular folder structure
- Dataclass-driven result contracts
- Error handling for missing files, empty transcript, and engine failures
- Future-ready extension point for video module

## Slide 8: Recruiter Impact
- Consistent evaluation
- Faster shortlisting
- Better candidate coaching feedback
- Clear audit trail per session

## Slide 9: Demo Script
1. Run `python main.py`
2. Show transcript extraction
3. Show section-wise scores
4. Open `reports/final_report.json`
5. Walk through risks, priorities, recommendations, recruiter summary

## Slide 10: Future Roadmap
- Video module integration (facial and posture confidence)
- Configurable scoring policies per company
- API service for ATS integration
- Dashboard for recruiter analytics
