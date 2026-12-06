from typing import Dict, List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.entities import Question, User
from app.services.code_executor import execute_code_in_sandbox
from app.services.security import get_current_user

router = APIRouter(prefix="/api/code", tags=["Sandboxed Coding"])


class CodeExecuteRequest(BaseModel):
    language: Literal["python", "java"]
    code: str = Field(..., min_length=1, max_length=20000)
    question_id: Optional[int] = None
    test_cases: Optional[List[Dict[str, str]]] = None


@router.post("/execute")
def run_code(
    payload: CodeExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cases = payload.test_cases or []
    if payload.question_id is not None:
        question = (
            db.query(Question)
            .options(joinedload(Question.interview))
            .filter(Question.question_id == payload.question_id)
            .first()
        )
        if not question:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        if question.interview.user_id != current_user.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        if question.coding_metadata and question.coding_metadata.get("test_cases"):
            cases = question.coding_metadata["test_cases"]

    if not cases:
        cases = [{"input": "", "expected_output": ""}]

    return execute_code_in_sandbox(payload.language, payload.code, cases)
