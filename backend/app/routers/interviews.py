from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload

from app.ai.gemini_service import gemini_service
from app.config import get_settings
from app.database.session import get_db
from app.models.entities import Answer, Evaluation, Interview, Question, Report, User
from app.schemas.interview import (
    AnswerResponse,
    AnswerSubmitRequest,
    DashboardSummaryResponse,
    EvaluateAnswerResponse,
    EvaluationResponse,
    InterviewCreateRequest,
    InterviewResponse,
    NextQuestionRequest,
    NextQuestionResponse,
    QuestionResponse,
    ReportResponse,
    ScoreTrendItem,
    TopicPerformanceItem,
)
from app.services.rate_limit import ai_rate_limiter
from app.services.communication_coach import analyze_communication_delivery
from app.services.report_service import build_report_pdf, generate_or_update_report
from app.services.security import get_current_user

router = APIRouter(tags=["Interviews & Reports"])


def _load_owned_interview(db: Session, interview_id: int, user_id: int) -> Interview:
    interview = (
        db.query(Interview)
        .options(
            joinedload(Interview.questions)
            .joinedload(Question.answer)
            .joinedload(Answer.evaluation),
            joinedload(Interview.report),
        )
        .filter(Interview.interview_id == interview_id)
        .first()
    )
    if not interview:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    if interview.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this interview.",
        )
    return interview


def _serialize_interview(interview: Interview, include_questions: bool = True) -> InterviewResponse:
    resp = InterviewResponse.model_validate(interview)
    if interview.report:
        resp.overall_score = interview.report.overall_score
    if not include_questions:
        resp.questions = []
    return resp


@router.get("/api/interviews/dashboard", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = (
        db.query(Interview)
        .options(
            joinedload(Interview.report),
            joinedload(Interview.questions)
            .joinedload(Question.answer)
            .joinedload(Answer.evaluation),
        )
        .filter(Interview.user_id == current_user.user_id)
        .order_by(Interview.created_at.desc())
        .all()
    )

    completed = [i for i in interviews if i.status == "completed" and i.report is not None]
    scores = [float(i.report.overall_score) for i in completed if i.report is not None]

    avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0
    best_score = round(max(scores), 2) if scores else 0.0

    topic_map: Dict[str, List[float]] = defaultdict(list)
    for iv in interviews:
        for q in iv.questions:
            if q.answer and q.answer.evaluation:
                topic_map[q.topic].append(float(q.answer.evaluation.score) * 10.0)

    topic_perf = [
        TopicPerformanceItem(
            topic=topic,
            average_score=round(sum(vals) / len(vals), 2),
            count=len(vals),
        )
        for topic, vals in topic_map.items()
    ]
    topic_perf.sort(key=lambda x: x.average_score, reverse=True)

    strengths = [t.topic for t in topic_perf if t.average_score >= 70.0][:4]
    weaknesses = [t.topic for t in reversed(topic_perf) if t.average_score < 70.0][:4]
    recommended = weaknesses[:] if weaknesses else ["Core Fundamentals", "Problem Solving", "System Design Basics"]

    score_trend = [
        ScoreTrendItem(
            interview_id=iv.interview_id,
            date=(iv.ended_at or iv.created_at).strftime("%Y-%m-%d"),
            role=iv.role,
            score=float(iv.report.overall_score),
        )
        for iv in reversed(completed[:10])
        if iv.report is not None
    ]

    recent = [_serialize_interview(iv, include_questions=False) for iv in interviews[:5]]

    return DashboardSummaryResponse(
        total_interviews=len(interviews),
        completed_interviews=len(completed),
        average_score=avg_score,
        best_score=best_score,
        topic_performance=topic_perf,
        score_trend=score_trend,
        strengths=strengths,
        weaknesses=weaknesses,
        recommended_topics=recommended,
        recent_interviews=recent,
    )


@router.get("/api/interviews", response_model=List[InterviewResponse])
def list_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = (
        db.query(Interview)
        .options(joinedload(Interview.report))
        .filter(Interview.user_id == current_user.user_id)
        .order_by(Interview.created_at.desc())
        .all()
    )
    return [_serialize_interview(iv, include_questions=False) for iv in interviews]


@router.post("/api/interviews", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
def create_interview(
    payload: InterviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleaned_topics = [t.strip() for t in payload.topics if t.strip()]
    interview = Interview(
        user_id=current_user.user_id,
        role=payload.role.strip(),
        experience_level=payload.experience_level,
        difficulty=payload.difficulty,
        interview_type=payload.interview_type,
        duration=payload.duration,
        topics=cleaned_topics,
        resume_summary=payload.resume_summary.strip() if payload.resume_summary else None,
        job_description=payload.job_description.strip() if payload.job_description else None,
        voice_consent=payload.voice_consent,
        status="created",
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return _serialize_interview(interview, include_questions=False)


@router.get("/api/interviews/{interview_id}", response_model=InterviewResponse)
def get_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    return _serialize_interview(interview, include_questions=True)


@router.post("/api/interviews/{interview_id}/start", response_model=InterviewResponse)
def start_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    if interview.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Interview is already completed.",
        )

    if interview.status == "created":
        interview.status = "in_progress"
        interview.started_at = datetime.now(timezone.utc)
        db.commit()

    if not interview.questions:
        settings = get_settings()
        ai_rate_limiter.check_and_record(current_user.user_id, settings.ai_rate_limit_per_minute)
        generated, _used_fallback = gemini_service.generate_question(
            role=interview.role,
            experience_level=interview.experience_level,
            difficulty=interview.difficulty,
            interview_type=interview.interview_type,
            topics=interview.topics or [],
            resume_summary=interview.resume_summary,
            job_description=interview.job_description,
            previous_questions=[],
        )
        q = Question(
            interview_id=interview.interview_id,
            question_text=generated.question_text,
            topic=generated.topic,
            difficulty=generated.difficulty,
            sequence_no=1,
            is_follow_up=generated.is_follow_up,
            question_type=generated.question_type,
            coding_metadata=(
                generated.coding_metadata.model_dump() if generated.coding_metadata else None
            ),
        )
        db.add(q)
        db.commit()

    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    return _serialize_interview(interview, include_questions=True)


@router.post("/api/interviews/{interview_id}/questions/next", response_model=NextQuestionResponse)
def next_question(
    interview_id: int,
    payload: NextQuestionRequest = NextQuestionRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    if interview.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot generate questions for a completed interview.",
        )
    if interview.status == "created":
        interview.status = "in_progress"
        interview.started_at = datetime.now(timezone.utc)

    settings = get_settings()
    ai_rate_limiter.check_and_record(current_user.user_id, settings.ai_rate_limit_per_minute)

    previous_questions = [q.question_text for q in interview.questions]
    next_seq = len(interview.questions) + 1

    # Adapt difficulty gradually based on most recent evaluated answer
    target_difficulty = interview.difficulty
    latest_context = None
    parent_qid = None
    if interview.questions:
        last_q = interview.questions[-1]
        if last_q.answer:
            ans = last_q.answer
            latest_context = f"Previous question: {last_q.question_text}\nCandidate answer: {ans.answer_text}"
            if ans.evaluation:
                if ans.evaluation.score >= 8.0:
                    target_difficulty = "Hard" if interview.difficulty != "Easy" else "Medium"
                elif ans.evaluation.score <= 4.0:
                    target_difficulty = "Easy" if interview.difficulty != "Hard" else "Medium"
                if payload.prefer_follow_up and not last_q.is_follow_up:
                    parent_qid = last_q.question_id
                    if ans.evaluation.suggestions:
                        latest_context += f"\nFocus gap: {ans.evaluation.missing_concepts[0] if ans.evaluation.missing_concepts else ans.evaluation.suggestions[0]}"

    generated, used_fallback = gemini_service.generate_question(
        role=interview.role,
        experience_level=interview.experience_level,
        difficulty=target_difficulty,
        interview_type=interview.interview_type,
        topics=interview.topics or [],
        resume_summary=interview.resume_summary,
        job_description=interview.job_description,
        previous_questions=previous_questions,
        latest_context=latest_context,
    )

    question = Question(
        interview_id=interview.interview_id,
        question_text=generated.question_text,
        topic=generated.topic,
        difficulty=generated.difficulty,
        sequence_no=next_seq,
        is_follow_up=generated.is_follow_up or bool(parent_qid),
        parent_question_id=parent_qid,
        question_type=generated.question_type,
        coding_metadata=(
            generated.coding_metadata.model_dump() if generated.coding_metadata else None
        ),
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return NextQuestionResponse(
        question=QuestionResponse.model_validate(question),
        used_fallback=used_fallback,
    )


@router.post("/api/questions/{question_id}/answers", response_model=AnswerResponse, status_code=status.HTTP_201_CREATED)
def submit_answer(
    question_id: int,
    payload: AnswerSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .options(joinedload(Question.interview), joinedload(Question.answer))
        .filter(Question.question_id == question_id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
    if question.interview.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to answer this question.",
        )

    if question.answer is not None:
        question.answer.answer_text = payload.answer_text.strip()
        question.answer.transcript = payload.transcript
        if payload.submitted_code is not None:
            question.answer.submitted_code = payload.submitted_code
        if payload.code_language is not None:
            question.answer.code_language = payload.code_language
        if payload.execution_result is not None:
            question.answer.execution_result = payload.execution_result
        answer = question.answer
    else:
        answer = Answer(
            question_id=question.question_id,
            answer_text=payload.answer_text.strip(),
            transcript=payload.transcript,
            submitted_code=payload.submitted_code,
            code_language=payload.code_language,
            execution_result=payload.execution_result,
        )
        db.add(answer)

    db.commit()
    db.refresh(answer)
    return AnswerResponse.model_validate(answer)


@router.post("/api/answers/{answer_id}/evaluate", response_model=EvaluateAnswerResponse)
def evaluate_answer(
    answer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    answer = (
        db.query(Answer)
        .options(
            joinedload(Answer.question).joinedload(Question.interview),
            joinedload(Answer.evaluation),
        )
        .filter(Answer.answer_id == answer_id)
        .first()
    )
    if not answer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Answer not found.")
    if answer.question.interview.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to evaluate this answer.",
        )

    settings = get_settings()
    ai_rate_limiter.check_and_record(current_user.user_id, settings.ai_rate_limit_per_minute)

    question = answer.question
    interview = question.interview

    eval_out, weighted_score, used_fallback, prompt_ver = gemini_service.evaluate_answer(
        role=interview.role,
        experience_level=interview.experience_level,
        difficulty=question.difficulty,
        topic=question.topic,
        question_text=question.question_text,
        answer_text=answer.answer_text,
        execution_result=answer.execution_result,
    )

    rubric_dict = eval_out.rubric_scores.model_dump()
    if answer.evaluation is None:
        evaluation = Evaluation(
            answer_id=answer.answer_id,
            score=weighted_score,
            rubric_scores=rubric_dict,
            feedback=eval_out.correctness_analysis,
            strengths=eval_out.strengths,
            missing_concepts=eval_out.missing_concepts,
            ideal_answer=eval_out.ideal_answer,
            suggestions=eval_out.suggestions,
            prompt_version=prompt_ver,
        )
        db.add(evaluation)
    else:
        evaluation = answer.evaluation
        evaluation.score = weighted_score
        evaluation.rubric_scores = rubric_dict
        evaluation.feedback = eval_out.correctness_analysis
        evaluation.strengths = eval_out.strengths
        evaluation.missing_concepts = eval_out.missing_concepts
        evaluation.ideal_answer = eval_out.ideal_answer
        evaluation.suggestions = eval_out.suggestions
        evaluation.prompt_version = prompt_ver

    db.commit()
    db.refresh(evaluation)
    return EvaluateAnswerResponse(
        evaluation=EvaluationResponse.model_validate(evaluation),
        communication_metrics=analyze_communication_delivery(answer.answer_text),
        suggested_follow_up=eval_out.follow_up_question,
        recommended_difficulty=eval_out.recommended_difficulty,
        used_fallback=used_fallback,
    )


@router.post("/api/interviews/{interview_id}/end", response_model=ReportResponse)
def end_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    if interview.status != "completed":
        interview.status = "completed"
        interview.ended_at = datetime.now(timezone.utc)
        db.commit()

    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    report = generate_or_update_report(db, interview)

    resp = ReportResponse.model_validate(report)
    resp.interview = _serialize_interview(interview, include_questions=True)
    return resp


@router.get("/api/interviews/{interview_id}/report", response_model=ReportResponse)
def get_interview_report(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _load_owned_interview(db, interview_id, current_user.user_id)
    report = interview.report
    if report is None:
        if interview.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Interview has not ended yet.",
            )
        report = generate_or_update_report(db, interview)

    resp = ReportResponse.model_validate(report)
    resp.interview = _serialize_interview(interview, include_questions=True)
    return resp


@router.get("/api/reports/{report_id}/pdf")
def download_report_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(Report)
        .options(
            joinedload(Report.interview)
            .joinedload(Interview.questions)
            .joinedload(Question.answer)
            .joinedload(Answer.evaluation)
        )
        .filter(Report.report_id == report_id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    if report.interview.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to download this report.",
        )

    pdf_bytes = build_report_pdf(current_user, report.interview, report)
    filename = f"InterviewPro_Report_{report.interview_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
