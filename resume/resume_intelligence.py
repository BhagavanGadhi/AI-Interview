import re
from pathlib import Path


SKILL_TOKEN_SPLIT = re.compile(r"[,\|/]")
YEAR_PATTERN = re.compile(r"(\d+)\+?\s*(?:years|yrs)", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")
PHONE_PATTERN = re.compile(r"(\+?\d[\d\-\s]{8,}\d)")


DOMAIN_KEYWORDS = {
    "backend": {"python", "django", "flask", "fastapi", "sql", "api", "microservice"},
    "data_science": {"pandas", "numpy", "machine learning", "tensorflow", "pytorch", "nlp"},
    "frontend": {"react", "javascript", "typescript", "html", "css", "angular", "vue"},
    "devops": {"docker", "kubernetes", "aws", "azure", "ci/cd", "terraform"},
    "testing": {"pytest", "selenium", "unit testing", "automation"},
}


def _read_pdf(path: Path):
    try:
        from pypdf import PdfReader
    except Exception:
        return ""

    try:
        reader = PdfReader(str(path))
        chunks = []
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
        return "\n".join(chunks)
    except Exception:
        return ""


def _read_docx(path: Path):
    try:
        import docx
    except Exception:
        return ""

    try:
        doc = docx.Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    except Exception:
        return ""


def extract_resume_text(resume_text=None, resume_path=None):
    if resume_text and str(resume_text).strip():
        return str(resume_text).strip()

    if not resume_path:
        return ""

    path = Path(resume_path)
    if not path.exists():
        return ""

    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore").strip()
    if suffix == ".pdf":
        return _read_pdf(path).strip()
    if suffix == ".docx":
        return _read_docx(path).strip()
    return path.read_text(encoding="utf-8", errors="ignore").strip()


def _extract_skills(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    skill_lines = []
    for line in lines:
        lowered = line.lower()
        if "skill" in lowered or "technology" in lowered or "tech stack" in lowered:
            skill_lines.append(line)

    blob = " | ".join(skill_lines) if skill_lines else text
    raw_tokens = []
    for token in SKILL_TOKEN_SPLIT.split(blob):
        token = re.sub(r"[^a-zA-Z0-9\+\#\.\-\s]", " ", token).strip()
        if len(token) < 2:
            continue
        raw_tokens.append(token)

    seen = set()
    skills = []
    for token in raw_tokens:
        norm = token.lower()
        if norm in seen:
            continue
        seen.add(norm)
        if norm in {"skills", "technology", "technologies", "tech", "stack"}:
            continue
        skills.append(token)

    return skills[:25]


def _extract_projects(text):
    project_lines = []
    for line in text.splitlines():
        lowered = line.lower().strip()
        if not lowered:
            continue
        if "project" in lowered or lowered.startswith("-") or lowered.startswith("*"):
            if len(line.strip()) > 14:
                project_lines.append(line.strip("-* ").strip())
    return project_lines[:10]


def _detect_domain(skills):
    scores = {domain: 0 for domain in DOMAIN_KEYWORDS}
    normalized = {s.lower() for s in skills}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        for keyword in keywords:
            if keyword in normalized:
                scores[domain] += 1
            else:
                for skill in normalized:
                    if keyword in skill:
                        scores[domain] += 1
                        break
    best = max(scores, key=scores.get) if scores else "general"
    return best if scores.get(best, 0) > 0 else "general"


def build_resume_profile(resume_text, candidate_id=None, job_goal=None, fallback_role="Software Engineer"):
    text = (resume_text or "").strip()
    if not text:
        return {
            "candidate_id": candidate_id,
            "name": "",
            "email": "",
            "phone": "",
            "skills": [],
            "projects": [],
            "experience_years": 0,
            "domain": "general",
            "job_goal": job_goal or fallback_role,
            "target_role": fallback_role,
            "resume_length": 0,
        }

    email = ""
    phone = ""
    name = ""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        name = lines[0][:80]

    email_match = EMAIL_PATTERN.search(text)
    if email_match:
        email = email_match.group(0)

    phone_match = PHONE_PATTERN.search(text)
    if phone_match:
        phone = phone_match.group(1).strip()

    skills = _extract_skills(text)
    projects = _extract_projects(text)
    year_matches = [int(match.group(1)) for match in YEAR_PATTERN.finditer(text)]
    experience_years = max(year_matches) if year_matches else 0
    domain = _detect_domain(skills)

    target_role = fallback_role
    lower = text.lower()
    if "data scientist" in lower or "data science" in lower:
        target_role = "Data Scientist"
    elif "backend" in lower:
        target_role = "Backend Engineer"
    elif "frontend" in lower:
        target_role = "Frontend Engineer"
    elif "devops" in lower:
        target_role = "DevOps Engineer"

    return {
        "candidate_id": candidate_id,
        "name": name,
        "email": email,
        "phone": phone,
        "skills": skills,
        "projects": projects,
        "experience_years": experience_years,
        "domain": domain,
        "job_goal": job_goal or target_role,
        "target_role": target_role,
        "resume_length": len(text),
    }


def generate_resume_aligned_questions(profile, question_count=8):
    skills = profile.get("skills", [])
    projects = profile.get("projects", [])
    goal = profile.get("job_goal", "Software Engineer")
    role = profile.get("target_role", "Software Engineer")
    exp = profile.get("experience_years", 0)

    primary_skill = skills[0] if skills else "your core technology stack"
    secondary_skill = skills[1] if len(skills) > 1 else "problem solving"
    primary_project = projects[0] if projects else "a project from your resume"

    questions = [
        f"Give a concise introduction and explain why you are targeting the {goal} role.",
        f"Walk me through {primary_project}. What was your exact ownership and measurable impact?",
        f"How have you applied {primary_skill} in a real scenario? Include architecture and trade-offs.",
        f"Tell me about a difficult problem you solved using {secondary_skill}.",
        "Describe a mistake you made in a project and how you fixed it.",
        "Tell me about a conflict in a team and how you handled it professionally.",
        f"What gaps do you currently have for the {role} role and what is your improvement plan?",
        "Why should we hire you for this role over other candidates?",
    ]

    if exp >= 2:
        questions.insert(
            4,
            "Describe a leadership or mentoring example where your decision improved project outcomes.",
        )

    return questions[:question_count]
