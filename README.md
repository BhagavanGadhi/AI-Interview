# AI Interview Intelligence Platform

Production-grade, modular AI interview analysis platform that transforms interview audio into recruiter-ready intelligence reports.

## What It Does
- Transcribes interview audio (Whisper)
- Computes section-wise scores (`0-10`) for:
  - Speech
  - Language
  - Content
  - Behavioral
  - Professional
  - Confidence (audio)
  - Semantic relevance (JD alignment)
- Produces overall weighted score
- Generates:
  - Structured explanations (`metric -> issue -> impact -> fix -> example`)
  - Risk warnings
  - Priority areas (Top 3)
  - Professional recommendations
  - Recruiter summary + candidate improvement plan
  - AI best-answer generation for interview questions (and general questions)
- Saves structured JSON reports with metadata/versioning
- Tracks benchmark percentile, trend, trajectory, and baseline comparison
- Optionally analyzes interview video for eye contact, posture, facial engagement, gestures, and head stability
- Combines audio/text + video into a final multimodal interview score

## Architecture
See `docs/ARCHITECTURE.md`.

## Quick Start
1. Create/activate virtual environment.
2. Install dependencies (`whisper`, `torch`, `librosa`, `sentence-transformers`, etc.).
3. (Optional for LLM) copy `.env.example` to `.env` and set `OPENAI_API_KEY`.
4. Run with runtime input:
   - `python main.py --text "your interview answer"`
   - or `python main.py --audio-path path/to/audio.m4a`
5. Run:

```powershell
python main.py
```

Report outputs:
- `reports/final_report.json`
- `reports/final_report_YYYYMMDD_HHMMSS.json`

## Professional Interface (Interview + Mock Interview)
Run Streamlit UI:

```powershell
streamlit run interface/streamlit_app.py
```

UI supports:
- Candidate interview evaluation with optional question input
- Answer text and/or uploaded audio
- Optional interview video analysis
- Automatic question inference when question is missing
- Mock interview mode with role-based question bank and multi-question scoring
- Resume-Driven Interview mode:
  - Upload/paste resume (`txt/pdf/docx`)
  - Auto-build candidate profile (skills/domain/experience)
  - Generate HR-style role and goal aligned questions
  - Evaluate each response with full scoring pipeline
  - Produce final interview overview (overall score, priorities, risks, recommendations)
- AI Answer Coach mode:
  - Ask any question
  - Get best-practice AI answer + follow-up talking points
  - Choose style: `short`, `detailed`, `hr`, `technical`, `leadership`

## Application API (Production Layer)
Run API server:

```powershell
uvicorn application.server:app --host 0.0.0.0 --port 8000
```

Open docs:
- `http://localhost:8000/docs`

Available endpoints:
- `GET /health`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/forgot-password`
- `POST /api/v1/auth/reset-password`
- `GET /api/v1/auth/me`
- `POST /api/v1/analyze`
- `POST /api/v1/ai-answer`
- `POST /api/v1/resume/profile`
- `POST /api/v1/resume/evaluate`

Protected endpoints require bearer token from login/register:
- Header: `Authorization: Bearer <access_token>`

Admin access:
- Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` to bootstrap an admin account.
- Admin-only endpoints:
  - `GET /api/v1/admin/users`
  - `GET /api/v1/admin/sessions`
  - `POST /api/v1/admin/users/{user_id}/promote`

Forgot password email delivery:
- Configure SMTP in `.env` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`).
- Without SMTP config, reset codes are generated but email delivery remains pending.

User activity persistence:
- Guided interview and resume-driven interview progress is stored per user.
- After login, in-progress preparation can be resumed from last saved state.

Admin reporting:
- Admin console includes member count, total users, total sessions, total logins, and login event reports.

## Optional LLM Mistake Explanations
The platform now supports AI-generated candidate mistake explanations.

Set:
- `OPENAI_API_KEY`
- optional `OPENAI_MODEL` (default: `gpt-4o-mini`)

Without API key, the system automatically falls back to deterministic rule-based explanations.

## Output Contract
Main output follows:

```json
{
  "session_metadata": {},
  "scores": {
    "speech": {},
    "language": {},
    "content": {},
    "behavior": {},
    "professional": {},
    "confidence": {},
    "semantic": {},
    "overall": 0
  },
  "risks": [],
  "explanations": {},
  "recommendations": [],
  "priorities": [],
  "section_wise_insights": {},
  "benchmark": {},
  "recruiter_summary": ""
}
```

## Project Structure
- `main.py` entrypoint
- `analyzer/` transcription layer
- `core/` pipeline + session metadata + schemas
- `engines/` scoring engines
- `audio/` confidence engine
- `nlp/` grammar + semantic analysis
- `intelligence/` explanations, risks, priorities, recommendations, summaries
- `reports/` report + benchmark engines
- `data/` dictionaries and job profiles
- `resume/` resume parsing + profile extraction + question generation
- `interview/` interview-session aggregation for resume-driven mode
- `video_module/` reserved for future multimodal extension

## Video Module
Video module is intentionally separated and can be integrated after audio+text intelligence stabilization.

## Presentation Guide
Use `docs/INTERVIEW_PRESENTATION.md` to present this project in interviews.
For deployment/public access, use `docs/APPLICATION_DEPLOYMENT.md`.
