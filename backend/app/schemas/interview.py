from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, computed_field

from app.services.communication_coach import (
    CommunicationMetricsSchema,
    analyze_communication_delivery,
)


ALLOWED_ROLES = {
    "Java Developer",
    "Python Developer",
    "Data Analyst",
    "Full Stack Developer",
    "SQL Developer",
    "Software Engineer",
}


class InterviewCreateRequest(BaseModel):
    role: str = Field(..., min_length=2, max_length=100)
    experience_level: Literal["Fresher", "1-3 years", "3-5 years"] = "Fresher"
    difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
    interview_type: Literal[
        "Technical", "HR", "Communication", "Fresher Campus", "Coding", "SQL", "Mixed"
    ] = "Technical"
    duration: Literal[15, 30, 45] = 30
    topics: List[str] = Field(default_factory=list)
    resume_summary: Optional[str] = Field(default=None, max_length=6000)
    job_description: Optional[str] = Field(default=None, max_length=6000)
    voice_consent: bool = False


class EvaluationResponse(BaseModel):
    evaluation_id: int
    answer_id: int
    score: float
    rubric_scores: Dict[str, float]
    feedback: str
    strengths: List[str]
    missing_concepts: List[str]
    ideal_answer: str
    suggestions: List[str]
    prompt_version: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AnswerSubmitRequest(BaseModel):
    answer_text: str = Field(..., min_length=1, max_length=15000)
    transcript: Optional[str] = Field(default=None, max_length=15000)
    submitted_code: Optional[str] = Field(default=None, max_length=20000)
    code_language: Optional[Literal["python", "java"]] = None
    execution_result: Optional[Dict[str, Any]] = None


class AnswerResponse(BaseModel):
    answer_id: int
    question_id: int
    answer_text: str
    transcript: Optional[str] = None
    submitted_code: Optional[str] = None
    code_language: Optional[str] = None
    execution_result: Optional[Dict[str, Any]] = None
    submitted_at: datetime
    evaluation: Optional[EvaluationResponse] = None

    @computed_field
    @property
    def communication_metrics(self) -> CommunicationMetricsSchema:
        return analyze_communication_delivery(self.answer_text)

    model_config = {"from_attributes": True}


class QuestionResponse(BaseModel):
    question_id: int
    interview_id: int
    question_text: str
    topic: str
    difficulty: str
    sequence_no: int
    is_follow_up: bool
    parent_question_id: Optional[int] = None
    question_type: str
    coding_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    answer: Optional[AnswerResponse] = None

    model_config = {"from_attributes": True}


class NextQuestionRequest(BaseModel):
    prefer_follow_up: bool = False


class NextQuestionResponse(BaseModel):
    question: QuestionResponse
    used_fallback: bool = False


class EvaluateAnswerResponse(BaseModel):
    evaluation: EvaluationResponse
    communication_metrics: Optional[CommunicationMetricsSchema] = None
    suggested_follow_up: Optional[str] = None
    recommended_difficulty: str
    used_fallback: bool = False


class InterviewResponse(BaseModel):
    interview_id: int
    user_id: int
    role: str
    experience_level: str
    difficulty: str
    interview_type: str
    duration: int
    topics: List[str] = Field(default_factory=list)
    resume_summary: Optional[str] = None
    job_description: Optional[str] = None
    voice_consent: bool
    status: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: datetime
    overall_score: Optional[float] = None
    questions: List[QuestionResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ReportResponse(BaseModel):
    report_id: int
    interview_id: int
    overall_score: float
    category_scores: Dict[str, float]
    topic_scores: Dict[str, float]
    summary: str
    recommendations: List[str]
    generated_at: datetime
    interview: Optional[InterviewResponse] = None

    model_config = {"from_attributes": True}


class TopicPerformanceItem(BaseModel):
    topic: str
    average_score: float
    count: int


class ScoreTrendItem(BaseModel):
    interview_id: int
    date: str
    role: str
    score: float


class DashboardSummaryResponse(BaseModel):
    total_interviews: int
    completed_interviews: int
    average_score: float
    best_score: float
    topic_performance: List[TopicPerformanceItem]
    score_trend: List[ScoreTrendItem]
    strengths: List[str]
    weaknesses: List[str]
    recommended_topics: List[str]
    recent_interviews: List[InterviewResponse]
