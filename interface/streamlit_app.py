from datetime import datetime, timedelta
import json
import os
import secrets
import tempfile
from pathlib import Path

import streamlit as st
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from application.database import Base, SessionLocal, engine, ensure_user_role_column
from application.email_service import send_reset_code_email
from application.models import InterviewSession, PasswordResetCode, User, UserActivity, UserLoginEvent
from application.security import hash_password, verify_password
from analyzer.speech_to_text import load_whisper_model, transcribe_audio_with_metadata
from core.pipeline import run_full_analysis, AnalysisError
from intelligence.answer_engine import generate_ai_best_answer
from interview.resume_interview_engine import build_resume_interview_summary
from resume.resume_intelligence import (
    build_resume_profile,
    extract_resume_text,
    generate_resume_aligned_questions,
)


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _apply_professional_theme():
    st.markdown(
        """
        <style>
        :root {
            --brand:#0E7490;
            --brand-2:#1D4ED8;
            --surface:#F8FAFC;
            --text:#0F172A;
        }
        .stApp { background: linear-gradient(135deg, #F8FAFC 0%, #EEF2FF 100%); }
        .hero {
            background: linear-gradient(90deg, var(--brand), var(--brand-2));
            padding: 1rem 1.2rem;
            border-radius: 12px;
            color: #ffffff;
            margin-bottom: 1rem;
        }
        .kpi-card {
            background: #ffffff;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.8rem 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _init_auth_storage():
    Base.metadata.create_all(bind=engine)
    ensure_user_role_column()
    _bootstrap_admin_local()


def _get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email.strip().lower()).first()


def _create_user(email: str, password: str, full_name: str):
    db = SessionLocal()
    try:
        if _get_user_by_email(db, email):
            return False, "Email is already registered."
        user = User(
            email=email.strip().lower(),
            full_name=(full_name or "").strip(),
            role="user",
            hashed_password=hash_password(password),
        )
        db.add(user)
        db.commit()
        return True, "Registration successful. Please login."
    finally:
        db.close()


def _login_user(email: str, password: str):
    db = SessionLocal()
    try:
        user = _get_user_by_email(db, email)
        if not user or not verify_password(password, user.hashed_password):
            return None
        db.add(UserLoginEvent(user_id=user.id, email=user.email, source="streamlit"))
        db.commit()
        return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role}
    finally:
        db.close()


def _save_user_activity(user_id: int, activity_type: str, payload: dict):
    db = SessionLocal()
    try:
        db.add(
            UserActivity(
                user_id=user_id,
                activity_type=activity_type,
                payload_json=json.dumps(payload, ensure_ascii=True),
            )
        )
        db.commit()
    finally:
        db.close()


def _load_latest_user_activity(user_id: int, activity_type: str):
    db = SessionLocal()
    try:
        row = (
            db.query(UserActivity)
            .filter(UserActivity.user_id == user_id, UserActivity.activity_type == activity_type)
            .order_by(UserActivity.created_at.desc())
            .first()
        )
        if not row:
            return None
        return json.loads(row.payload_json or "{}")
    except Exception:
        return None
    finally:
        db.close()


def _bootstrap_admin_local():
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "").strip()
    full_name = os.getenv("ADMIN_FULL_NAME", "Platform Admin").strip()
    if not email or not password:
        return
    db = SessionLocal()
    try:
        existing = _get_user_by_email(db, email)
        if existing:
            if (existing.role or "user").lower() != "admin":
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


def _render_auth_page():
    st.markdown(
        """
        <div class="hero">
          <h2 style="margin:0;">AI INTERVIEW ANALYZER</h2>
          <p style="margin:0.35rem 0 0 0;">Secure access for interview intelligence, resume-driven interviews, and AI answer coaching.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.subheader("Sign in to continue")
    tab_login, tab_register, tab_forgot = st.tabs(["Login", "Register", "Forgot Password"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submit_login = st.form_submit_button("Login")
        if submit_login:
            user = _login_user(email, password)
            if not user:
                st.error("Invalid email or password.")
            else:
                st.session_state.auth_user = user
                st.session_state.activities_restored = False
                st.success("Login successful.")
                st.rerun()

    with tab_register:
        with st.form("register_form"):
            full_name = st.text_input("Full Name")
            email = st.text_input("Email", key="reg_email")
            password = st.text_input("Password", type="password", key="reg_pass")
            confirm = st.text_input("Confirm Password", type="password")
            submit_register = st.form_submit_button("Create Account")
        if submit_register:
            if not email.strip() or not password.strip():
                st.error("Email and password are required.")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters.")
            elif password != confirm:
                st.error("Passwords do not match.")
            else:
                ok, message = _create_user(email, password, full_name)
                if ok:
                    st.success(message)
                else:
                    st.error(message)

    with tab_forgot:
        st.caption("Step 1: Request code")
        with st.form("forgot_form"):
            forgot_email = st.text_input("Registered Email")
            request_code_btn = st.form_submit_button("Send Reset Code")
        if request_code_btn:
            email = forgot_email.strip().lower()
            if not email:
                st.error("Email is required.")
            else:
                db = SessionLocal()
                try:
                    user = _get_user_by_email(db, email)
                    if user:
                        db.query(PasswordResetCode).filter(
                            PasswordResetCode.email == email,
                            PasswordResetCode.used.is_(False),
                        ).update({"used": True})
                        code = f"{secrets.randbelow(10**6):06d}"
                        db.add(
                            PasswordResetCode(
                                email=email,
                                code=code,
                                expires_at=datetime.utcnow() + timedelta(minutes=15),
                                used=False,
                            )
                        )
                        db.commit()
                        if send_reset_code_email(email, code):
                            st.success("Reset code sent to email.")
                        else:
                            st.warning("Email delivery is not configured yet. Reset code generated but not delivered.")
                    else:
                        st.success("If the email exists, a reset code has been sent.")
                finally:
                    db.close()

        st.caption("Step 2: Reset password")
        with st.form("reset_form"):
            reset_email = st.text_input("Email", key="reset_email")
            reset_code = st.text_input("Verification Code")
            new_password = st.text_input("New Password", type="password")
            confirm_password = st.text_input("Confirm New Password", type="password")
            reset_btn = st.form_submit_button("Reset Password")
        if reset_btn:
            if not reset_email.strip() or not reset_code.strip() or not new_password.strip():
                st.error("All fields are required.")
            elif len(new_password) < 6:
                st.error("New password must be at least 6 characters.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                email = reset_email.strip().lower()
                db = SessionLocal()
                try:
                    user = _get_user_by_email(db, email)
                    if not user:
                        st.error("Invalid email or code.")
                    else:
                        row = (
                            db.query(PasswordResetCode)
                            .filter(
                                PasswordResetCode.email == email,
                                PasswordResetCode.code == reset_code.strip(),
                                PasswordResetCode.used.is_(False),
                            )
                            .order_by(PasswordResetCode.created_at.desc())
                            .first()
                        )
                        if not row:
                            st.error("Invalid email or code.")
                        elif row.expires_at < datetime.utcnow():
                            row.used = True
                            db.commit()
                            st.error("Code expired. Please request a new code.")
                        else:
                            user.hashed_password = hash_password(new_password)
                            row.used = True
                            db.commit()
                            st.success("Password reset successful. Please login.")
                finally:
                    db.close()


def _restore_activities_once():
    if st.session_state.get("activities_restored", False):
        return
    user = st.session_state.get("auth_user") or {}
    user_id = user.get("id")
    if not user_id:
        return

    guided = _load_latest_user_activity(user_id, "guided_interview")
    if guided and guided.get("status") == "in_progress":
        st.session_state.guided_interview = guided.get("state")

    resume = _load_latest_user_activity(user_id, "resume_interview")
    if resume and resume.get("status") == "in_progress":
        st.session_state.resume_interview = resume.get("state")

    st.session_state.activities_restored = True


def run_admin_console():
    st.header("Admin Console")
    st.caption("Admin-only access for users and interview session records.")

    db = SessionLocal()
    try:
        users = db.query(User).order_by(User.created_at.desc()).all()
        sessions = db.query(InterviewSession).order_by(InterviewSession.created_at.desc()).limit(200).all()
        login_events = db.query(UserLoginEvent).order_by(UserLoginEvent.created_at.desc()).limit(300).all()
        total_users = len(users)
        total_admins = len([u for u in users if (u.role or "user") == "admin"])
        total_members = total_users - total_admins
        total_sessions = len(sessions)
        total_logins = db.query(UserLoginEvent).count()
        unique_logged_in_users = db.query(UserLoginEvent.email).distinct().count()
    finally:
        db.close()

    st.subheader("Admin Summary")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Members", total_members)
    c2.metric("Total Users", total_users)
    c3.metric("Total Sessions", total_sessions)
    c4.metric("Total Logins", total_logins)
    st.caption(f"Unique logged-in users: {unique_logged_in_users}")

    st.subheader("Users")
    st.json(
        [
            {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
                "created_at": user.created_at.isoformat() + "Z",
            }
            for user in users
        ]
    )

    st.subheader("Promote User To Admin")
    with st.form("promote_user_form"):
        target_email = st.text_input("User Email")
        promote_btn = st.form_submit_button("Promote")
    if promote_btn:
        if not target_email.strip():
            st.error("Email is required.")
        else:
            db = SessionLocal()
            try:
                user = _get_user_by_email(db, target_email)
                if not user:
                    st.error("User not found.")
                else:
                    user.role = "admin"
                    db.commit()
                    st.success(f"{user.email} promoted to admin.")
            finally:
                db.close()

    st.subheader("Interview Sessions")
    st.json(
        [
            {
                "id": row.id,
                "user_id": row.user_id,
                "session_id": row.session_id,
                "candidate_id": row.candidate_id,
                "overall_score": row.overall_score,
                "overall_interview_score": row.overall_interview_score,
                "created_at": row.created_at.isoformat() + "Z",
            }
            for row in sessions
        ]
    )

    st.subheader("Login Reports")
    st.json(
        [
            {
                "id": row.id,
                "user_id": row.user_id,
                "email": row.email,
                "source": row.source,
                "created_at": row.created_at.isoformat() + "Z",
            }
            for row in login_events
        ]
    )


def _load_mock_bank():
    path = ROOT / "data" / "mock_question_bank.json"
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _save_upload(uploaded_file, suffix):
    if uploaded_file is None:
        return None
    temp_dir = ROOT / "tmp_uploads"
    temp_dir.mkdir(exist_ok=True)
    temp_path = temp_dir / f"{next(tempfile._get_candidate_names())}{suffix}"
    temp_path.write_bytes(uploaded_file.read())
    return str(temp_path)


def _render_results(results):
    st.subheader("Interview Scores")
    scores = results["scores"]
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.metric("Overall (Audio)", scores["overall"])
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.metric("Overall (Interview)", scores.get("overall_interview", scores["overall"]))
        st.markdown("</div>", unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.metric("Content", scores["content"]["score"])
        st.markdown("</div>", unsafe_allow_html=True)

    st.json(
        {
            "recruiter_summary": results["recruiter_summary"],
            "candidate_overview": results.get("candidate_overview", {}),
            "ai_best_answer": results.get("ai_best_answer", {}),
            "priorities": results["priorities"],
            "recommendations": results["recommendations"],
            "risks": results["risks"],
        }
    )
def _selected_scores_view(results, selected_sections):
    scores = results.get("scores", {})
    filtered = {
        "overall": scores.get("overall"),
        "overall_interview": scores.get("overall_interview"),
    }
    for section in selected_sections:
        if section in scores:
            filtered[section] = scores[section]
    return filtered

def _build_resume_job_description(profile):
    skills = profile.get("skills", [])[:10]
    projects = profile.get("projects", [])[:5]
    goal = profile.get("job_goal", "Software Engineer")
    target_role = profile.get("target_role", "Software Engineer")
    domain = profile.get("domain", "general")

    return (
        f"Candidate target goal: {goal}\n"
        f"Target role: {target_role}\n"
        f"Domain: {domain}\n"
        f"Known skills: {', '.join(skills) if skills else 'Not explicitly listed'}\n"
        f"Resume projects/highlights: {', '.join(projects) if projects else 'Not explicitly listed'}\n"
        "Evaluate answer quality for recruiter readiness, role relevance, depth, and communication."
    )


def run_single_analysis():
    st.header("Interview Analysis")
    with st.form("analysis_form"):
        candidate_id = st.text_input("Candidate ID", value="")
        job_role = st.text_input("Job Role", value="Software Engineer")
        experience = st.selectbox("Experience Level", ["Fresher", "Experienced"])
        interview_type = st.selectbox("Interview Type", ["Technical", "Behavioral", "Mixed"])
        job_description = st.text_area("Job Description", height=140)
        question = st.text_input("Interview Question (optional)")
        answer_text = st.text_area("Candidate Answer (optional if audio provided)", height=120)
        audio_file = st.file_uploader("Upload Answer Audio", type=["wav", "mp3", "m4a"])
        video_file = st.file_uploader("Upload Interview Video (optional)", type=["mp4", "mov", "avi", "mkv"])
        required_skills = st.text_input("Required Skills (comma separated)", value="Python, API, SQL")
        submit = st.form_submit_button("Run Evaluation")

    if not submit:
        return

    transcript = answer_text.strip()
    audio_duration = 0.0
    audio_path = None

    if audio_file is not None:
        audio_path = _save_upload(audio_file, ".m4a")
        model = load_whisper_model()
        payload = transcribe_audio_with_metadata(model, audio_path)
        transcript = payload["transcript"] if not transcript else transcript
        audio_duration = payload["duration_seconds"]

    if not transcript:
        st.error("Provide either answer text or audio.")
        return

    video_path = _save_upload(video_file, Path(video_file.name).suffix.lower() or ".mp4") if video_file is not None else None
    skills = [s.strip() for s in required_skills.split(",") if s.strip()]

    try:
        results = run_full_analysis(
            text=transcript,
            audio_duration=audio_duration,
            audio_path=audio_path,
            video_path=video_path,
            interview_question=question or None,
            candidate_id=candidate_id or None,
            job_role=job_role,
            experience_level=experience,
            interview_type=interview_type,
            job_description=job_description or None,
            required_skills=skills,
        )
    except AnalysisError as exc:
        st.error(f"Analysis failed: {exc}")
        return

    _render_results(results)


def run_mock_interview():
    st.header("Mock Interview Mode")
    bank = _load_mock_bank()
    role = st.selectbox("Role", list(bank.keys()))
    level = st.selectbox("Level", list(bank[role].keys()))
    questions = bank[role][level]

    if "mock_idx" not in st.session_state:
        st.session_state.mock_idx = 0
        st.session_state.mock_results = []

    idx = st.session_state.mock_idx
    if idx >= len(questions):
        st.success("Mock interview completed.")
        if st.session_state.mock_results:
            avg = sum(item["scores"]["overall"] for item in st.session_state.mock_results) / len(st.session_state.mock_results)
            st.metric("Average Overall Score", round(avg, 2))
            st.write("Common Priorities:")
            all_priorities = []
            for item in st.session_state.mock_results:
                all_priorities.extend(item.get("priorities", []))
            freq = {}
            for p in all_priorities:
                freq[p] = freq.get(p, 0) + 1
            st.json(dict(sorted(freq.items(), key=lambda x: x[1], reverse=True)))
        if st.button("Restart Mock Interview"):
            st.session_state.mock_idx = 0
            st.session_state.mock_results = []
        return

    st.subheader(f"Question {idx + 1}/{len(questions)}")
    st.info(questions[idx])
    answer = st.text_area("Your Answer", key=f"mock_answer_{idx}", height=140)

    if st.button("Submit Answer"):
        if not answer.strip():
            st.error("Answer is required.")
            return
        result = run_full_analysis(
            text=answer.strip(),
            interview_question=questions[idx],
            job_role=role,
            experience_level=level,
            interview_type="Mock",
            required_skills=["Communication", "Problem Solving", "Technical Depth"],
        )
        st.session_state.mock_results.append(result)
        st.session_state.mock_idx += 1
        st.rerun()


def run_resume_driven_interview():
    st.header("Resume-Driven HR Interview")
    st.caption("Upload/paste resume, set job goal, generate targeted interview questions, and evaluate end-to-end.")

    with st.form("resume_profile_form"):
        candidate_id = st.text_input("Candidate ID", value="")
        target_role = st.text_input("Target Role", value="Software Engineer")
        experience = st.selectbox("Experience Level", ["Fresher", "Experienced"], key="resume_level")
        interview_type = st.selectbox("Interview Type", ["HR", "Technical", "Mixed"], key="resume_interview_type")
        job_goal = st.text_input("Candidate Job Goal", value="Get selected for a Software Engineer role")
        resume_text = st.text_area("Resume Text (paste)", height=200)
        resume_file = st.file_uploader("Or Upload Resume", type=["txt", "md", "pdf", "docx"])
        question_count = st.slider("Number of Questions", min_value=5, max_value=12, value=8)
        generate_btn = st.form_submit_button("Generate Resume-Driven Interview")

    if generate_btn:
        resume_path = None
        if resume_file is not None:
            suffix = Path(resume_file.name).suffix.lower() or ".txt"
            resume_path = _save_upload(resume_file, suffix)

        parsed_resume = extract_resume_text(resume_text=resume_text, resume_path=resume_path)
        if not parsed_resume:
            st.error("Resume content is required. Paste text or upload a readable resume file.")
            return

        profile = build_resume_profile(
            parsed_resume,
            candidate_id=candidate_id or None,
            job_goal=job_goal.strip() or None,
            fallback_role=target_role,
        )
        questions = generate_resume_aligned_questions(profile, question_count=question_count)
        st.session_state.resume_interview = {
            "profile": profile,
            "questions": questions,
            "idx": 0,
            "results": [],
            "experience": experience,
            "interview_type": interview_type,
            "target_role": target_role,
            "job_description": _build_resume_job_description(profile),
        }
        user = st.session_state.get("auth_user") or {}
        if user.get("id"):
            _save_user_activity(
                user["id"],
                "resume_interview",
                {"status": "in_progress", "state": st.session_state.resume_interview},
            )
        st.rerun()

    state = st.session_state.get("resume_interview")
    if not state:
        return

    profile = state["profile"]
    questions = state["questions"]
    idx = state["idx"]
    results = state["results"]

    st.subheader("Candidate Profile (from Resume)")
    st.json(
        {
            "name": profile.get("name"),
            "candidate_id": profile.get("candidate_id"),
            "target_role": state.get("target_role"),
            "job_goal": profile.get("job_goal"),
            "domain": profile.get("domain"),
            "experience_years": profile.get("experience_years"),
            "skills": profile.get("skills", [])[:12],
        }
    )

    if idx >= len(questions):
        st.success("Resume-driven interview completed.")
        final_summary = build_resume_interview_summary(results, profile)
        st.metric("Final Overall Score", final_summary["overall_score"])
        st.metric("Final Interview Score (Audio+Video aware)", final_summary["overall_interview_score"])
        st.json(final_summary)

        if st.button("Reset Resume Interview"):
            user = st.session_state.get("auth_user") or {}
            if user.get("id"):
                _save_user_activity(user["id"], "resume_interview", {"status": "completed", "state": {}})
            st.session_state.pop("resume_interview", None)
            st.rerun()
        return

    st.subheader(f"Question {idx + 1}/{len(questions)}")
    st.info(questions[idx])
    answer = st.text_area("Candidate Answer", key=f"resume_answer_{idx}", height=140)

    if st.button("Submit Resume Interview Answer"):
        if not answer.strip():
            st.error("Answer is required.")
            return

        try:
            result = run_full_analysis(
                text=answer.strip(),
                interview_question=questions[idx],
                candidate_id=profile.get("candidate_id"),
                job_role=state.get("target_role", "Software Engineer"),
                experience_level=state.get("experience", "Fresher"),
                interview_type=state.get("interview_type", "HR"),
                job_description=state.get("job_description"),
                required_skills=profile.get("skills", []),
            )
        except AnalysisError as exc:
            st.error(f"Analysis failed: {exc}")
            return

        state["results"].append(result)
        state["idx"] += 1
        st.session_state.resume_interview = state
        user = st.session_state.get("auth_user") or {}
        if user.get("id"):
            status = "completed" if state["idx"] >= len(state["questions"]) else "in_progress"
            _save_user_activity(user["id"], "resume_interview", {"status": status, "state": state})
        st.rerun()


def run_ai_answer_coach():
    st.header("AI Answer Coach")
    st.caption("Ask any interview question (or any question) and get a best-practice AI answer.")

    with st.form("ai_answer_form"):
        question = st.text_area("Question", height=120)
        target_role = st.text_input("Target Role (optional)", value="Software Engineer")
        experience = st.selectbox("Experience Level", ["Fresher", "Experienced"], key="coach_level")
        skills = st.text_input("Skills Context (comma separated)", value="Python, SQL, APIs")
        style = st.selectbox(
            "Answer Style",
            ["short", "detailed", "hr", "technical", "leadership"],
            index=0,
        )
        submit = st.form_submit_button("Generate Best Answer")

    if not submit:
        return

    if not question.strip():
        st.error("Question is required.")
        return

    payload = generate_ai_best_answer(
        question.strip(),
        context={
            "target_role": target_role.strip() or "Software Engineer",
            "experience_level": experience,
            "skills": [s.strip() for s in skills.split(",") if s.strip()],
        },
        style=style,
    )
    st.json(payload)
def run_guided_interview():
    st.header("Start Interview (Guided)")
    st.caption("Select sections based on your need, then start interview with runtime audio/video options.")

    default_sections = ["speech", "language", "content", "behavior", "professional", "confidence", "semantic"]
    available_sections = ["speech", "language", "content", "behavior", "professional", "confidence", "semantic", "video"]

    with st.form("guided_setup_form"):
        candidate_id = st.text_input("Candidate ID", value="")
        job_role = st.text_input("Job Role", value="Software Engineer")
        experience = st.selectbox("Experience Level", ["Fresher", "Experienced"], key="guided_level")
        interview_type = st.selectbox("Interview Type", ["Technical", "Behavioral", "Mixed", "HR"], key="guided_type")
        required_skills = st.text_input("Required Skills (comma separated)", value="Python, Communication, Problem Solving")
        question_count = st.slider("Questions", min_value=3, max_value=10, value=5)
        selected_sections = st.multiselect("Sections To Evaluate", available_sections, default=default_sections)
        use_audio = st.checkbox("Use audio upload per answer", value=True)
        use_video = st.checkbox("Use video upload per answer", value=False)
        custom_questions = st.text_area(
            "Interview Questions (one per line, optional)",
            height=120,
            placeholder="Tell me about yourself.\nDescribe a challenging project.\nWhy should we hire you?",
        )
        start_btn = st.form_submit_button("Start Interview")

    if start_btn:
        questions = [q.strip() for q in custom_questions.splitlines() if q.strip()]
        if not questions:
            questions = [
                "Tell me about yourself and your career goal.",
                "Describe a project where you made measurable impact.",
                "Explain a difficult technical problem and your solution.",
                "Describe a team conflict and how you resolved it.",
                "Why should we hire you for this role?",
            ]
        questions = questions[:question_count]
        st.session_state.guided_interview = {
            "candidate_id": candidate_id or None,
            "job_role": job_role,
            "experience": experience,
            "interview_type": interview_type,
            "required_skills": [s.strip() for s in required_skills.split(",") if s.strip()],
            "selected_sections": selected_sections or default_sections,
            "use_audio": use_audio,
            "use_video": use_video,
            "questions": questions,
            "idx": 0,
            "results": [],
        }
        user = st.session_state.get("auth_user") or {}
        if user.get("id"):
            _save_user_activity(
                user["id"],
                "guided_interview",
                {"status": "in_progress", "state": st.session_state.guided_interview},
            )
        st.rerun()

    state = st.session_state.get("guided_interview")
    if not state:
        return

    idx = state["idx"]
    questions = state["questions"]
    if idx >= len(questions):
        st.success("Interview finished.")
        all_results = state["results"]
        if all_results:
            avg = round(sum(item["scores"]["overall"] for item in all_results) / len(all_results), 2)
            st.metric("Average Overall Score", avg)
            st.write("Section-Wise Views Based On Your Selection")
            final_views = [_selected_scores_view(item, state["selected_sections"]) for item in all_results]
            st.json(final_views)
        if st.button("Reset Guided Interview"):
            user = st.session_state.get("auth_user") or {}
            if user.get("id"):
                _save_user_activity(user["id"], "guided_interview", {"status": "completed", "state": {}})
            st.session_state.pop("guided_interview", None)
            st.rerun()
        return

    st.subheader(f"Question {idx + 1}/{len(questions)}")
    st.info(questions[idx])
    answer_text = st.text_area("Answer Text (optional if audio provided)", key=f"guided_answer_{idx}", height=140)

    audio_file = None
    video_file = None
    if state["use_audio"]:
        audio_file = st.file_uploader("Upload Answer Audio", type=["wav", "mp3", "m4a"], key=f"guided_audio_{idx}")
    if state["use_video"]:
        video_file = st.file_uploader(
            "Upload Interview Video",
            type=["mp4", "mov", "avi", "mkv"],
            key=f"guided_video_{idx}",
        )

    if st.button("Submit Response"):
        transcript = answer_text.strip()
        audio_duration = 0.0
        audio_path = None
        video_path = None

        if audio_file is not None:
            audio_path = _save_upload(audio_file, ".m4a")
            model = load_whisper_model()
            payload = transcribe_audio_with_metadata(model, audio_path)
            transcript = payload["transcript"] if not transcript else transcript
            audio_duration = payload["duration_seconds"]

        if video_file is not None:
            video_path = _save_upload(video_file, Path(video_file.name).suffix.lower() or ".mp4")

        if not transcript:
            st.error("Provide answer text or audio.")
            return

        try:
            result = run_full_analysis(
                text=transcript,
                audio_duration=audio_duration,
                audio_path=audio_path,
                video_path=video_path,
                interview_question=questions[idx],
                candidate_id=state["candidate_id"],
                job_role=state["job_role"],
                experience_level=state["experience"],
                interview_type=state["interview_type"],
                required_skills=state["required_skills"],
            )
        except AnalysisError as exc:
            st.error(f"Analysis failed: {exc}")
            return

        state["results"].append(result)
        state["idx"] += 1
        st.session_state.guided_interview = state
        user = st.session_state.get("auth_user") or {}
        if user.get("id"):
            status = "completed" if state["idx"] >= len(state["questions"]) else "in_progress"
            _save_user_activity(user["id"], "guided_interview", {"status": status, "state": state})

        st.write("Selected Section Scores For This Answer")
        st.json(_selected_scores_view(result, state["selected_sections"]))
        st.rerun()

def main():
    st.set_page_config(page_title="AI INTERVIEW ANALYZER", layout="wide")
    _apply_professional_theme()
    _init_auth_storage()

    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None

    if not st.session_state.auth_user:
        _render_auth_page()
        return
    _restore_activities_once()

    st.markdown(
        """
        <div class="hero">
          <h2 style="margin:0;">AI INTERVIEW ANALYZER</h2>
          <p style="margin:0.35rem 0 0 0;">Professional interview analysis, AI answer coaching, resume-driven interviews, and recruiter-ready scoring.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.title("AI INTERVIEW ANALYZER")
    st.caption("Audio + Video interview scoring, risks, candidate overview, and mock interview practice.")

    with st.sidebar:
        user = st.session_state.auth_user or {}
        st.markdown(f"**Logged in:** `{user.get('email', 'unknown')}`")
        st.markdown(f"**Role:** `{user.get('role', 'user')}`")
        if st.button("Logout"):
            st.session_state.auth_user = None
            st.rerun()
        st.divider()
        st.subheader("Platform Modules")
        st.markdown(
            "- Interview Evaluation\n"
            "- Start Interview (Guided)\n"
            "- Mock Interview\n"
            "- Resume-Driven Interview\n"
            "- AI Answer Coach\n"
            "- Video Scoring (runtime upload)"
        )
        st.caption("No fixed sample video path is required. Video is provided at runtime.")

    tabs = [
        "Interview Evaluation",
        "Start Interview",
        "Mock Interview",
        "Resume-Driven Interview",
        "AI Answer Coach",
    ]
    is_admin = (st.session_state.auth_user or {}).get("role", "user") == "admin"
    if is_admin:
        tabs.append("Admin Console")
    tab_handles = st.tabs(tabs)
    tab1, tab2, tab3, tab4, tab5 = tab_handles[:5]
    with tab1:
        run_single_analysis()
    with tab2:
        run_guided_interview()
    with tab3:
        run_mock_interview()
    with tab4:
        run_resume_driven_interview()
    with tab5:
        run_ai_answer_coach()
    if is_admin:
        with tab_handles[5]:
            run_admin_console()


if __name__ == "__main__":
    main()




