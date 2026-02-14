from datetime import datetime, timedelta
import os
import secrets
from pathlib import Path
import json

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from application.database import Base, SessionLocal, engine, ensure_user_role_column, get_db
from application.models import InterviewSession, User, UserActivity, UserLoginEvent
from application.schemas import (
    AiAnswerRequest,
    AnalyzeRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    ResumeEvaluateRequest,
    ResumeProfileRequest,
    TokenResponse,
)
from application.security import create_access_token, decode_access_token, hash_password, verify_password
from application.email_service import send_reset_code_email
from application.models import PasswordResetCode
from core.pipeline import AnalysisError, run_full_analysis
from intelligence.answer_engine import generate_ai_best_answer
from interview.resume_interview_engine import build_resume_interview_summary
from resume.resume_intelligence import build_resume_profile, generate_resume_aligned_questions

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


APP_VERSION = "1.1.0"

app = FastAPI(
    title="AI Interview Intelligence Platform API",
    description="Production-ready API for interview analysis, AI answer coaching, and resume-driven interview workflows.",
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
Base.metadata.create_all(bind=engine)
ensure_user_role_column()


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    ensure_user_role_column()
    _bootstrap_admin_user()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    email = decode_access_token(token)
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if (current_user.role or "user").lower() != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


def _bootstrap_admin_user():
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "").strip()
    full_name = os.getenv("ADMIN_FULL_NAME", "Platform Admin").strip()
    if not email or not password:
        return

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            if existing.role != "admin":
                existing.role = "admin"
                db.commit()
            return
        admin = User(
            email=email,
            full_name=full_name,
            role="admin",
            hashed_password=hash_password(password),
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()


def _save_session_record(db: Session, user_id: int | None, result: dict):
    scores = result.get("scores", {})
    session_meta = result.get("session_metadata", {})
    session_row = InterviewSession(
        user_id=user_id,
        session_id=session_meta.get("session_id", ""),
        candidate_id=session_meta.get("candidate_id", ""),
        overall_score=float(scores.get("overall", 0.0) or 0.0),
        overall_interview_score=float(scores.get("overall_interview", scores.get("overall", 0.0)) or 0.0),
        recruiter_summary=result.get("recruiter_summary", ""),
        report_path="reports/final_report.json",
    )
    db.add(session_row)
    db.commit()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "ai-interview-intelligence-platform",
        "version": APP_VERSION,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@app.post("/api/v1/auth/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email is already registered")

    user = User(
        email=payload.email.strip().lower(),
        full_name=(payload.full_name or "").strip(),
        role="user",
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.email)
    return TokenResponse(access_token=token)


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    db.add(
        UserLoginEvent(
            user_id=user.id,
            email=user.email,
            source="api",
        )
    )
    db.commit()
    token = create_access_token(subject=user.email)
    return TokenResponse(access_token=token)


@app.post("/api/v1/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"status": "ok", "message": "If the email exists, a reset code has been sent."}

    db.query(PasswordResetCode).filter(
        PasswordResetCode.email == email,
        PasswordResetCode.used.is_(False),
    ).update({"used": True})
    db.commit()

    code = f"{secrets.randbelow(10**6):06d}"
    expires_at = datetime.utcnow() + timedelta(minutes=15)
    row = PasswordResetCode(
        email=email,
        code=code,
        expires_at=expires_at,
        used=False,
    )
    db.add(row)
    db.commit()

    sent = send_reset_code_email(email, code)
    if not sent:
        return {
            "status": "pending_email_config",
            "message": "Reset code generated but email delivery is not configured.",
        }
    return {"status": "ok", "message": "Reset code sent to your email."}


@app.post("/api/v1/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    code = payload.code.strip()

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or code")

    row = (
        db.query(PasswordResetCode)
        .filter(
            PasswordResetCode.email == email,
            PasswordResetCode.code == code,
            PasswordResetCode.used.is_(False),
        )
        .order_by(PasswordResetCode.created_at.desc())
        .first()
    )
    if not row:
        raise HTTPException(status_code=400, detail="Invalid email or code")
    if row.expires_at < datetime.utcnow():
        row.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="Reset code expired")

    user.hashed_password = hash_password(payload.new_password)
    row.used = True
    db.commit()
    return {"status": "ok", "message": "Password reset successful."}


@app.post("/api/v1/activity/save")
def save_activity(
    activity_type: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = UserActivity(
        user_id=current_user.id,
        activity_type=activity_type.strip().lower(),
        payload_json=json.dumps(payload, ensure_ascii=True),
    )
    db.add(row)
    db.commit()
    return {"status": "ok"}


@app.get("/api/v1/activity/latest")
def latest_activity(
    activity_type: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(UserActivity)
        .filter(
            UserActivity.user_id == current_user.id,
            UserActivity.activity_type == activity_type.strip().lower(),
        )
        .order_by(UserActivity.created_at.desc())
        .first()
    )
    if not row:
        return {"activity_type": activity_type, "payload": None}
    try:
        payload = json.loads(row.payload_json or "{}")
    except Exception:
        payload = None
    return {
        "activity_type": row.activity_type,
        "payload": payload,
        "created_at": row.created_at.isoformat() + "Z",
    }


@app.get("/api/v1/auth/me")
def me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "created_at": current_user.created_at.isoformat() + "Z",
    }


@app.post("/api/v1/analyze")
def analyze_interview(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        result = run_full_analysis(
            text=payload.transcript,
            audio_duration=payload.audio_duration,
            audio_path=payload.audio_path,
            video_path=payload.video_path,
            interview_question=payload.interview_question,
            candidate_id=payload.candidate_id,
            job_role=payload.job_role,
            experience_level=payload.experience_level,
            interview_type=payload.interview_type,
            job_description=payload.job_description,
            required_skills=payload.required_skills,
        )
        _save_session_record(db, current_user.id, result)
        return result
    except AnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unhandled error: {exc}")


@app.post("/api/v1/ai-answer")
def ai_answer(
    payload: AiAnswerRequest,
    current_user: User = Depends(get_current_user),
):
    _ = current_user
    answer = generate_ai_best_answer(
        payload.question,
        context={
            "target_role": payload.target_role,
            "experience_level": payload.experience_level,
            "skills": payload.skills,
        },
        style=payload.style,
    )
    return answer


@app.post("/api/v1/resume/profile")
def resume_profile(
    payload: ResumeProfileRequest,
    current_user: User = Depends(get_current_user),
):
    _ = current_user
    profile = build_resume_profile(
        payload.resume_text,
        candidate_id=payload.candidate_id,
        job_goal=payload.job_goal,
        fallback_role=payload.target_role,
    )
    questions = generate_resume_aligned_questions(
        profile,
        question_count=max(5, min(payload.question_count, 12)),
    )
    return {"profile": profile, "questions": questions}


@app.post("/api/v1/resume/evaluate")
def resume_evaluate(
    payload: ResumeEvaluateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = build_resume_profile(
        payload.resume_text,
        candidate_id=payload.candidate_id,
        job_goal=payload.job_goal,
        fallback_role=payload.target_role,
    )
    questions = generate_resume_aligned_questions(profile, question_count=8)
    job_description = (
        f"Candidate target goal: {profile.get('job_goal')}\n"
        f"Target role: {payload.target_role}\n"
        f"Domain: {profile.get('domain')}\n"
        f"Skills: {', '.join(profile.get('skills', [])[:10])}\n"
        "Evaluate role relevance, clarity, depth, ownership, and professionalism."
    )

    qa_pairs = payload.qa_pairs or []
    if not qa_pairs:
        raise HTTPException(status_code=400, detail="qa_pairs is required for evaluation.")

    results = []
    for idx, pair in enumerate(qa_pairs):
        question = pair.get("question") or (questions[idx] if idx < len(questions) else "General interview question")
        answer = (pair.get("answer") or "").strip()
        if not answer:
            continue

        try:
            result = run_full_analysis(
                text=answer,
                interview_question=question,
                candidate_id=payload.candidate_id,
                job_role=payload.target_role,
                experience_level=payload.experience_level,
                interview_type=payload.interview_type,
                job_description=job_description,
                required_skills=profile.get("skills", []),
            )
        except AnalysisError as exc:
            raise HTTPException(status_code=400, detail=f"Q{idx + 1} failed: {exc}")

        results.append(result)
        _save_session_record(db, current_user.id, result)

    summary = build_resume_interview_summary(results, profile)
    return {
        "profile": profile,
        "questions_used": [pair.get("question") for pair in qa_pairs if pair.get("question")],
        "question_count": len(results),
        "final_summary": summary,
        "question_results": results,
    }


@app.get("/api/v1/admin/users")
def admin_list_users(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    _ = admin_user
    rows = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": row.id,
            "email": row.email,
            "full_name": row.full_name,
            "role": row.role,
            "created_at": row.created_at.isoformat() + "Z",
        }
        for row in rows
    ]


@app.get("/api/v1/admin/sessions")
def admin_list_sessions(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    _ = admin_user
    rows = db.query(InterviewSession).order_by(InterviewSession.created_at.desc()).limit(200).all()
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "session_id": row.session_id,
            "candidate_id": row.candidate_id,
            "overall_score": row.overall_score,
            "overall_interview_score": row.overall_interview_score,
            "created_at": row.created_at.isoformat() + "Z",
        }
        for row in rows
    ]


@app.get("/api/v1/admin/logins")
def admin_list_logins(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    _ = admin_user
    rows = db.query(UserLoginEvent).order_by(UserLoginEvent.created_at.desc()).limit(500).all()
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "email": row.email,
            "source": row.source,
            "created_at": row.created_at.isoformat() + "Z",
        }
        for row in rows
    ]


@app.get("/api/v1/admin/summary")
def admin_summary(
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    _ = admin_user
    total_users = db.query(User).count()
    total_admins = db.query(User).filter(User.role == "admin").count()
    total_members = total_users - total_admins
    total_sessions = db.query(InterviewSession).count()
    total_logins = db.query(UserLoginEvent).count()
    logged_in_members = db.query(UserLoginEvent.email).distinct().count()
    return {
        "total_users": total_users,
        "total_members": total_members,
        "total_admins": total_admins,
        "total_sessions": total_sessions,
        "total_logins": total_logins,
        "unique_logged_in_users": logged_in_members,
    }


@app.post("/api/v1/admin/users/{user_id}/promote")
def admin_promote_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    _ = admin_user
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.role = "admin"
    db.commit()
    return {"status": "ok", "user_id": target.id, "role": target.role}
