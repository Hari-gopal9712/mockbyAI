from typing import Optional
from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.models.entities import User
from app.services.resume_service import parse_resume_pdf
from app.services.security import get_current_user

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


@router.post("")
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    job_description: Optional[str] = Form(default=None),
    _current_user: User = Depends(get_current_user),
):
    content = await file.read()
    return parse_resume_pdf(
        file_bytes=content,
        filename=file.filename or "resume.pdf",
        content_type=file.content_type,
        job_description=job_description,
    )
