from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CodingMetadataSchema(BaseModel):
    title: str
    language_options: List[str] = Field(default_factory=lambda: ["python", "java"])
    constraints: List[str] = Field(default_factory=list)
    examples: List[Dict[str, str]] = Field(default_factory=list)
    starter_code: Dict[str, str] = Field(default_factory=dict)
    test_cases: List[Dict[str, str]] = Field(default_factory=list)


class GeneratedQuestionSchema(BaseModel):
    question_text: str = Field(..., min_length=10)
    topic: str = Field(..., min_length=2, max_length=100)
    difficulty: Literal["Easy", "Medium", "Hard"]
    question_type: Literal["conceptual", "hr", "sql", "coding", "communication", "fresher"] = "conceptual"
    is_follow_up: bool = False
    coding_metadata: Optional[CodingMetadataSchema] = None


class RubricScoresSchema(BaseModel):
    technical_correctness: float = Field(..., ge=0.0, le=10.0)
    conceptual_understanding: float = Field(..., ge=0.0, le=10.0)
    relevance: float = Field(..., ge=0.0, le=10.0)
    explanation_clarity: float = Field(..., ge=0.0, le=10.0)
    completeness: float = Field(..., ge=0.0, le=10.0)


class EvaluationOutputSchema(BaseModel):
    rubric_scores: RubricScoresSchema
    correctness_analysis: str = Field(..., min_length=10)
    strengths: List[str] = Field(default_factory=list)
    missing_concepts: List[str] = Field(default_factory=list)
    ideal_answer: str = Field(..., min_length=10)
    suggestions: List[str] = Field(default_factory=list)
    follow_up_question: Optional[str] = None
    recommended_difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
