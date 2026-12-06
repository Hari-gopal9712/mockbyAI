import re
from io import BytesIO
from typing import Dict, List, Optional

from fastapi import HTTPException, status
from pypdf import PdfReader

from app.config import get_settings

KNOWN_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Angular", "Vue",
    "FastAPI", "Django", "Flask", "Spring Boot", "Spring", "Hibernate", "Node.js",
    "Express", "SQL", "MySQL", "PostgreSQL", "SQLite", "MongoDB", "Redis",
    "HTML", "CSS", "Tailwind CSS", "Docker", "Kubernetes", "AWS", "GCP", "Azure",
    "Git", "REST API", "GraphQL", "Pandas", "NumPy", "Scikit-learn", "Power BI",
    "Tableau", "Excel", "Pytest", "JUnit", "Microservices", "Linux", "CI/CD",
]


def _extract_matching_skills(text: str) -> List[str]:
    found: List[str] = []
    lower_text = text.lower()
    for skill in KNOWN_SKILLS:
        # Word-boundary aware match for short tokens like SQL, Git, Java, C
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, lower_text):
            found.append(skill)
    return found


def _extract_lines_matching(text: str, keywords: tuple[str, ...], limit: int = 4) -> List[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    hits: List[str] = []
    for line in lines:
        low = line.lower()
        if any(k in low for k in keywords) and 8 <= len(line) <= 220:
            hits.append(line)
        if len(hits) >= limit:
            break
    return hits


def parse_resume_pdf(
    file_bytes: bytes,
    filename: str,
    content_type: Optional[str],
    job_description: Optional[str] = None,
) -> Dict[str, object]:
    """Validate and extract evidence-only details from an uploaded PDF resume."""
    settings = get_settings()
    max_bytes = settings.max_resume_size_mb * 1024 * 1024

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) resume files are supported.",
        )
    if content_type and content_type not in ("application/pdf", "application/x-pdf", "application/octet-stream"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file content type. Please upload a valid PDF.",
        )
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Resume exceeds maximum allowed size of {settings.max_resume_size_mb} MB.",
        )
    if not file_bytes.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File header is not a valid PDF document.",
        )

    try:
        reader = PdfReader(BytesIO(file_bytes))
        pages_text = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not parse the uploaded PDF file.",
        ) from exc

    full_text = "\n".join(pages_text).strip()
    if not full_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No selectable text could be extracted from this PDF.",
        )

    detected_skills = _extract_matching_skills(full_text)
    education_highlights = _extract_lines_matching(
        full_text, ("b.tech", "b.e", "b.sc", "m.tech", "mca", "bachelor", "master", "university", "college", "degree"), limit=3
    )
    project_highlights = _extract_lines_matching(
        full_text, ("project", "built", "developed", "implemented", "designed", "intern", "experience"), limit=4
    )

    summary_parts: List[str] = []
    if detected_skills:
        summary_parts.append(f"Verified skills: {', '.join(detected_skills)}.")
    if education_highlights:
        summary_parts.append(f"Education: {'; '.join(education_highlights)}.")
    if project_highlights:
        summary_parts.append(f"Projects/Experience: {'; '.join(project_highlights[:2])}.")
    if not summary_parts:
        summary_parts.append(full_text[:500])

    jd_requirements: List[str] = []
    skill_gaps: List[str] = []
    if job_description and job_description.strip():
        jd_requirements = _extract_matching_skills(job_description)
        resume_set = {s.lower() for s in detected_skills}
        skill_gaps = [req for req in jd_requirements if req.lower() not in resume_set]

    return {
        "filename": filename,
        "extracted_chars": len(full_text),
        "detected_skills": detected_skills,
        "education_highlights": education_highlights,
        "project_highlights": project_highlights,
        "resume_summary": " ".join(summary_parts)[:2500],
        "jd_requirements": jd_requirements,
        "skill_gaps": skill_gaps,
    }
