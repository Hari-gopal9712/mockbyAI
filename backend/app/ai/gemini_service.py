import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError

from app.ai.fallback_bank import FALLBACK_QUESTIONS, find_matching_bank_item
from app.config import get_settings
from app.prompts.v1 import ANSWER_EVALUATION_PROMPT, PROMPT_VERSION, QUESTION_GENERATION_PROMPT
from app.schemas.ai import (
    CodingMetadataSchema,
    EvaluationOutputSchema,
    GeneratedQuestionSchema,
    RubricScoresSchema,
)
from app.services.communication_coach import analyze_communication_delivery

logger = logging.getLogger(__name__)


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def compute_weighted_score(rubric_scores: RubricScoresSchema) -> float:
    """Calculate weighted score (0-10 scale) using configured rubric weights."""
    weights = get_settings().rubric_weights
    total = (
        rubric_scores.technical_correctness * weights.get("technical_correctness", 0.35)
        + rubric_scores.conceptual_understanding * weights.get("conceptual_understanding", 0.25)
        + rubric_scores.relevance * weights.get("relevance", 0.15)
        + rubric_scores.explanation_clarity * weights.get("explanation_clarity", 0.15)
        + rubric_scores.completeness * weights.get("completeness", 0.10)
    )
    return round(min(10.0, max(0.0, total)), 2)


class GeminiInterviewService:
    """Handles AI question generation & structured evaluation with Gemini and safe fallback."""

    def _call_gemini_raw(self, prompt: str) -> str:
        settings = get_settings()
        if not settings.gemini_api_key.strip():
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key.strip())

        def _invoke() -> str:
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0.4},
            )
            return response.text or ""

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(_invoke)
            try:
                return future.result(timeout=settings.ai_timeout_seconds)
            except FuturesTimeoutError as exc:
                raise TimeoutError("Gemini request timed out.") from exc

    def _parse_and_validate(self, raw_text: str, schema_cls):
        cleaned = _strip_json_fences(raw_text)
        data = json.loads(cleaned)
        return schema_cls.model_validate(data)

    def generate_question(
        self,
        *,
        role: str,
        experience_level: str,
        difficulty: str,
        interview_type: str,
        topics: List[str],
        resume_summary: Optional[str],
        job_description: Optional[str],
        previous_questions: List[str],
        latest_context: Optional[str] = None,
    ) -> Tuple[GeneratedQuestionSchema, bool]:
        """Returns (GeneratedQuestionSchema, used_fallback)."""
        settings = get_settings()
        if settings.gemini_api_key.strip() and interview_type != "Coding":
            prompt = QUESTION_GENERATION_PROMPT.format(
                role=role,
                experience_level=experience_level,
                difficulty=difficulty,
                interview_type=interview_type,
                topics=", ".join(topics) if topics else "Role fundamentals",
                resume_summary=resume_summary or "None provided",
                job_description=job_description or "None provided",
                previous_questions="\n".join(f"- {q}" for q in previous_questions) or "None",
                latest_context=latest_context or "None",
            )
            for attempt in range(2):
                try:
                    raw = self._call_gemini_raw(prompt)
                    parsed = self._parse_and_validate(raw, GeneratedQuestionSchema)
                    # Prevent duplicate exact questions
                    if parsed.question_text.strip().lower() not in {
                        q.strip().lower() for q in previous_questions
                    }:
                        return parsed, False
                except (json.JSONDecodeError, ValidationError) as err:
                    logger.warning("Gemini question JSON validation attempt %d failed: %s", attempt + 1, err)
                except Exception as err:
                    logger.warning("Gemini question generation error (falling back): %s", err)
                    break

        return (
            self._fallback_question(
                role=role,
                difficulty=difficulty,
                interview_type=interview_type,
                topics=topics,
                resume_summary=resume_summary,
                job_description=job_description,
                previous_questions=previous_questions,
                latest_context=latest_context,
            ),
            True,
        )

    def evaluate_answer(
        self,
        *,
        role: str,
        experience_level: str,
        difficulty: str,
        topic: str,
        question_text: str,
        answer_text: str,
        execution_result: Optional[Dict[str, Any]] = None,
    ) -> Tuple[EvaluationOutputSchema, float, bool, str]:
        """Returns (EvaluationOutputSchema, weighted_score, used_fallback, prompt_version)."""
        settings = get_settings()
        if settings.gemini_api_key.strip():
            combined_answer = answer_text
            if execution_result:
                combined_answer += (
                    f"\n\n[Code Execution Summary: passed {execution_result.get('passed_count', 0)}"
                    f"/{execution_result.get('total_count', 0)} test cases, "
                    f"compiled={execution_result.get('compiled')}]"
                )
            prompt = ANSWER_EVALUATION_PROMPT.format(
                role=role,
                experience_level=experience_level,
                difficulty=difficulty,
                topic=topic,
                question_text=question_text,
                answer_text=combined_answer,
            )
            for attempt in range(2):
                try:
                    raw = self._call_gemini_raw(prompt)
                    parsed = self._parse_and_validate(raw, EvaluationOutputSchema)
                    score = compute_weighted_score(parsed.rubric_scores)
                    return parsed, score, False, PROMPT_VERSION
                except (json.JSONDecodeError, ValidationError) as err:
                    logger.warning("Gemini evaluation JSON validation attempt %d failed: %s", attempt + 1, err)
                except Exception as err:
                    logger.warning("Gemini evaluation error (falling back): %s", err)
                    break

        fallback = self._fallback_evaluate(
            role=role,
            difficulty=difficulty,
            topic=topic,
            question_text=question_text,
            answer_text=answer_text,
            execution_result=execution_result,
        )
        score = compute_weighted_score(fallback.rubric_scores)
        return fallback, score, True, f"{PROMPT_VERSION}-fallback"

    def _fallback_question(
        self,
        *,
        role: str,
        difficulty: str,
        interview_type: str,
        topics: List[str],
        resume_summary: Optional[str],
        job_description: Optional[str],
        previous_questions: List[str],
        latest_context: Optional[str],
    ) -> GeneratedQuestionSchema:
        asked = {q.strip().lower() for q in previous_questions}

        # Check if latest_context includes a suggested follow-up that wasn't asked yet
        if latest_context and "FOLLOW_UP:" in latest_context:
            candidate_fu = latest_context.split("FOLLOW_UP:", 1)[1].strip()
            if len(candidate_fu) >= 12 and candidate_fu.lower() not in asked:
                return GeneratedQuestionSchema(
                    question_text=candidate_fu,
                    topic=topics[0] if topics else "Follow-up Deep Dive",
                    difficulty=difficulty if difficulty in {"Easy", "Medium", "Hard"} else "Medium",
                    question_type=(
                        "communication"
                        if interview_type == "Communication"
                        else "fresher"
                        if interview_type == "Fresher Campus"
                        else "hr"
                        if interview_type == "HR"
                        else "conceptual"
                    ),
                    is_follow_up=True,
                )

        # Tailor a resume/JD question once if provided and not yet asked
        if resume_summary and len(previous_questions) == 1:
            q_text = (
                f"Based on the skills and projects listed in your resume ({resume_summary[:180].strip()}...), "
                f"walk through one technical decision or trade-off you made and how you validated the outcome."
            )
            if q_text.lower() not in asked:
                return GeneratedQuestionSchema(
                    question_text=q_text,
                    topic="Resume Project Deep Dive",
                    difficulty=difficulty if difficulty in {"Easy", "Medium", "Hard"} else "Medium",
                    question_type="conceptual",
                    is_follow_up=False,
                )

        if job_description and len(previous_questions) == 2:
            q_text = (
                f"Considering this role requirement from the job description — \"{job_description[:160].strip()}...\" — "
                f"how would you apply your {role} background to solve a production problem in that area?"
            )
            if q_text.lower() not in asked:
                return GeneratedQuestionSchema(
                    question_text=q_text,
                    topic="Job Description Alignment",
                    difficulty=difficulty if difficulty in {"Easy", "Medium", "Hard"} else "Medium",
                    question_type="conceptual",
                    is_follow_up=False,
                )

        def _score_candidate(item: Dict[str, Any]) -> int:
            score = 0
            if role in item["roles"]:
                score += 5
            if interview_type in item["interview_types"]:
                score += 5
            elif interview_type == "Mixed":
                score += 3
            if item["difficulty"] == difficulty:
                score += 3
            if topics and any(t.lower() in item["topic"].lower() for t in topics):
                score += 4
            return score

        candidates = [
            item for item in FALLBACK_QUESTIONS if item["question_text"].strip().lower() not in asked
        ]
        if interview_type == "Coding":
            coding_candidates = [c for c in candidates if c["question_type"] == "coding"]
            if coding_candidates:
                candidates = coding_candidates
        elif interview_type == "HR":
            hr_candidates = [c for c in candidates if c["question_type"] == "hr" or "HR" in c["interview_types"]]
            if hr_candidates:
                candidates = hr_candidates
        elif interview_type == "Communication":
            comm_candidates = [c for c in candidates if c["question_type"] == "communication" or "Communication" in c["interview_types"]]
            if comm_candidates:
                candidates = comm_candidates
        elif interview_type == "Fresher Campus":
            fresher_candidates = [c for c in candidates if "Fresher Campus" in c["interview_types"]]
            if fresher_candidates:
                candidates = fresher_candidates
        elif interview_type == "SQL":
            sql_candidates = [c for c in candidates if c["question_type"] == "sql"]
            if sql_candidates:
                candidates = sql_candidates

        if candidates:
            best = max(candidates, key=_score_candidate)
            coding_meta = (
                CodingMetadataSchema.model_validate(best["coding_metadata"])
                if best.get("coding_metadata")
                else None
            )
            return GeneratedQuestionSchema(
                question_text=best["question_text"],
                topic=best["topic"],
                difficulty=best["difficulty"],
                question_type=best["question_type"],
                is_follow_up=False,
                coding_metadata=coding_meta,
            )

        # Synthetic fallback if all bank items were exhausted
        chosen_topic = topics[len(previous_questions) % len(topics)] if topics else f"{role} Architecture"
        idx = len(previous_questions) + 1
        return GeneratedQuestionSchema(
            question_text=(
                f"Question {idx}: For a {role} ({difficulty} level), explain a common failure mode or edge case "
                f"in {chosen_topic} and how you test or mitigate it."
            ),
            topic=chosen_topic,
            difficulty=difficulty if difficulty in {"Easy", "Medium", "Hard"} else "Medium",
            question_type="hr" if interview_type == "HR" else "conceptual",
            is_follow_up=False,
        )

    def _fallback_evaluate(
        self,
        *,
        role: str,
        difficulty: str,
        topic: str,
        question_text: str,
        answer_text: str,
        execution_result: Optional[Dict[str, Any]] = None,
    ) -> EvaluationOutputSchema:
        clean = answer_text.strip()
        words = re.findall(r"[a-zA-Z0-9_+#.-]+", clean.lower())
        word_count = len(words)
        unique_words = set(words)

        bank_item = find_matching_bank_item(question_text)
        expected_kw = bank_item["expected_keywords"] if bank_item else [
            topic.lower().split()[0], "example", "because", "performance", "complexity", "edge"
        ]
        matched_kw = [kw for kw in expected_kw if kw in clean.lower()]
        missing_kw = [kw for kw in expected_kw if kw not in clean.lower()]

        # Anti-fluff / anti-empty guard: do not reward length without relevant substance
        kw_ratio = len(matched_kw) / max(1, len(expected_kw))
        has_explanation_cues = any(
            cue in clean.lower()
            for cue in ("because", "therefore", "for example", "when", "so that", "trade-off", "whereas", "while")
        )

        if word_count < 5:
            tech = 1.5
            concept = 1.0
            rel = 2.0
            clarity = 2.0
            comp = 1.0
        else:
            tech = min(9.5, 2.5 + kw_ratio * 7.0)
            concept = min(9.5, 2.0 + kw_ratio * 5.5 + (1.8 if has_explanation_cues else 0.0))
            rel = min(9.5, 3.5 + kw_ratio * 6.0)
            clarity = min(9.0, 4.0 + (2.5 if word_count >= 18 else 0.5) + (1.5 if len(unique_words) >= 12 else 0.0))
            comp = min(9.5, 2.0 + kw_ratio * 6.5 + (1.0 if word_count >= 35 else 0.0))

        if execution_result and execution_result.get("total_count", 0) > 0:
            pass_ratio = execution_result.get("passed_count", 0) / execution_result["total_count"]
            tech = round(min(10.0, tech * 0.4 + pass_ratio * 10.0 * 0.6), 2)
            comp = round(min(10.0, comp * 0.4 + pass_ratio * 10.0 * 0.6), 2)

        rubric = RubricScoresSchema(
            technical_correctness=round(tech, 2),
            conceptual_understanding=round(concept, 2),
            relevance=round(rel, 2),
            explanation_clarity=round(clarity, 2),
            completeness=round(comp, 2),
        )

        weighted = compute_weighted_score(rubric)
        if weighted >= 7.5:
            rec_diff = "Hard" if difficulty != "Easy" else "Medium"
        elif weighted <= 4.5:
            rec_diff = "Easy" if difficulty != "Hard" else "Medium"
        else:
            rec_diff = difficulty if difficulty in {"Easy", "Medium", "Hard"} else "Medium"

        strengths = []
        if matched_kw:
            strengths.append(f"Addressed key concepts: {', '.join(matched_kw[:4])}.")
        if has_explanation_cues:
            strengths.append("Included reasoning or cause-and-effect framing.")
        if not strengths:
            strengths.append("Attempted to respond directly to the prompt.")

        missing_concepts = (
            [f"Cover '{kw}' in the context of {topic}." for kw in missing_kw[:3]]
            if missing_kw
            else ["Provide a concrete production or edge-case example to deepen the answer."]
        )

        ideal_answer = (
            bank_item["ideal_answer"]
            if bank_item
            else (
                f"A complete {role} response on {topic} should clearly define the core mechanism, "
                f"explain why it works that way, and discuss trade-offs or edge cases."
            )
        )

        follow_up = (
            bank_item.get("follow_up")
            if bank_item
            else f"Can you share a concrete edge case or debugging scenario involving {topic}?"
        )

        analysis = (
            f"Covered {len(matched_kw)}/{len(expected_kw)} core concepts for {topic}. "
            + (
                "Strong conceptual foundation; refine missing nuances below."
                if weighted >= 7.0
                else "Answer is too brief or misses key technical mechanisms; focus on explaining why/how."
            )
        )

        suggestions = [
            "Explain the underlying mechanism ('how' and 'why'), not just definitions.",
            "Include at least one concrete example, complexity note, or edge case.",
        ]

        delivery = analyze_communication_delivery(clean)
        is_comm_or_hr = bank_item is not None and bank_item.get("question_type") in {
            "communication",
            "hr",
            "fresher",
        }
        if is_comm_or_hr:
            if delivery.has_structure_cues:
                strengths.append("Used clear structural transitions or STAR/example framing.")
            if delivery.filler_word_count >= 2:
                missing_concepts.append(
                    f"Detected {delivery.filler_word_count} filler word(s) ({', '.join(delivery.detected_fillers[:3])}); reduce fillers for crisper delivery."
                )
            suggestions = [
                delivery.delivery_tip,
                "Anchor behavioral/HR points in a real project, internship, or academic example with a clear outcome.",
            ]

        return EvaluationOutputSchema(
            rubric_scores=rubric,
            correctness_analysis=analysis,
            strengths=strengths,
            missing_concepts=missing_concepts,
            ideal_answer=ideal_answer,
            suggestions=suggestions,
            follow_up_question=follow_up,
            recommended_difficulty=rec_diff,
        )


gemini_service = GeminiInterviewService()
