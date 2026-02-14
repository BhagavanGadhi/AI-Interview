from typing import List, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5)
    password: str = Field(..., min_length=6)
    full_name: str = ""


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5)
    password: str = Field(..., min_length=6)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5)


class ResetPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5)
    code: str = Field(..., min_length=4, max_length=16)
    new_password: str = Field(..., min_length=6)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AnalyzeRequest(BaseModel):
    transcript: str = Field(..., min_length=1)
    candidate_id: Optional[str] = None
    job_role: str = "Software Engineer"
    experience_level: str = "Fresher"
    interview_type: str = "Technical"
    interview_question: Optional[str] = None
    job_description: Optional[str] = None
    required_skills: List[str] = []
    audio_duration: float = 0.0
    audio_path: Optional[str] = None
    video_path: Optional[str] = None


class AiAnswerRequest(BaseModel):
    question: str = Field(..., min_length=1)
    target_role: str = "Software Engineer"
    experience_level: str = "Fresher"
    skills: List[str] = []
    style: str = "short"


class ResumeProfileRequest(BaseModel):
    resume_text: str = Field(..., min_length=1)
    candidate_id: Optional[str] = None
    job_goal: Optional[str] = None
    target_role: str = "Software Engineer"
    question_count: int = 8


class ResumeEvaluateRequest(BaseModel):
    candidate_id: Optional[str] = None
    target_role: str = "Software Engineer"
    experience_level: str = "Fresher"
    interview_type: str = "HR"
    job_goal: Optional[str] = None
    resume_text: str = Field(..., min_length=1)
    qa_pairs: List[dict] = []
