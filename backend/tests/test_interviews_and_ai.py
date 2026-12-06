from unittest.mock import patch

from app.ai.gemini_service import compute_weighted_score, gemini_service
from app.schemas.ai import RubricScoresSchema


def _register_and_headers(client, name: str, email: str):
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_weighted_rubric_score_calculation():
    scores = RubricScoresSchema(
        technical_correctness=8.0,      # 0.35 * 8 = 2.8
        conceptual_understanding=6.0,   # 0.25 * 6 = 1.5
        relevance=10.0,                 # 0.15 * 10 = 1.5
        explanation_clarity=8.0,        # 0.15 * 8 = 1.2
        completeness=5.0,               # 0.10 * 5 = 0.5
    )
    assert compute_weighted_score(scores) == 7.5


def test_full_interview_lifecycle_and_pdf_report(client):
    headers = _register_and_headers(client, "Kiran", "kiran@example.com")

    # 1. Create interview
    create_res = client.post(
        "/api/interviews",
        headers=headers,
        json={
            "role": "Java Developer",
            "experience_level": "Fresher",
            "difficulty": "Medium",
            "interview_type": "Technical",
            "duration": 30,
            "topics": ["Java Core", "Java Collections"],
        },
    )
    assert create_res.status_code == 201
    interview = create_res.json()
    interview_id = interview["interview_id"]
    assert interview["role"] == "Java Developer"
    assert interview["duration"] == 30
    assert interview["status"] == "created"

    # 2. Start interview -> generates question 1
    start_res = client.post(f"/api/interviews/{interview_id}/start", headers=headers)
    assert start_res.status_code == 200
    started = start_res.json()
    assert started["status"] == "in_progress"
    assert len(started["questions"]) == 1
    q1 = started["questions"][0]

    # 3. Submit answer for Q1
    ans_res = client.post(
        f"/api/questions/{q1['question_id']}/answers",
        headers=headers,
        json={
            "answer_text": (
                "HashMap uses an array of buckets indexed by hashCode and resolves collisions "
                "using linked lists or balanced trees. Because lookups compare both hash and equals, "
                "equals and hashCode must stay consistent."
            )
        },
    )
    assert ans_res.status_code == 201
    ans1 = ans_res.json()

    # 4. Evaluate answer
    eval_res = client.post(f"/api/answers/{ans1['answer_id']}/evaluate", headers=headers)
    assert eval_res.status_code == 200
    ev = eval_res.json()["evaluation"]
    assert 0.0 <= ev["score"] <= 10.0
    assert "technical_correctness" in ev["rubric_scores"]
    assert ev["ideal_answer"]

    # 5. Request follow-up / next question -> should not repeat Q1
    next_res = client.post(
        f"/api/interviews/{interview_id}/questions/next",
        headers=headers,
        json={"prefer_follow_up": True},
    )
    assert next_res.status_code == 200
    q2 = next_res.json()["question"]
    assert q2["sequence_no"] == 2
    assert q2["question_text"] != q1["question_text"]

    # 6. End interview -> generates report
    end_res = client.post(f"/api/interviews/{interview_id}/end", headers=headers)
    assert end_res.status_code == 200
    report = end_res.json()
    assert report["overall_score"] > 0
    assert report["recommendations"]

    # 7. Fetch report & download PDF
    rep_get = client.get(f"/api/interviews/{interview_id}/report", headers=headers)
    assert rep_get.status_code == 200

    pdf_res = client.get(f"/api/reports/{report['report_id']}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # 8. Dashboard reflects completed interview
    dash_res = client.get("/api/interviews/dashboard", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_interviews"] == 1
    assert dash["completed_interviews"] == 1
    assert dash["average_score"] == report["overall_score"]


def test_ownership_isolation_blocks_other_users(client):
    headers_a = _register_and_headers(client, "User A", "usera@example.com")
    headers_b = _register_and_headers(client, "User B", "userb@example.com")

    create_res = client.post(
        "/api/interviews",
        headers=headers_a,
        json={"role": "Python Developer", "difficulty": "Easy", "interview_type": "Technical", "duration": 15},
    )
    iv_id = create_res.json()["interview_id"]
    start_res = client.post(f"/api/interviews/{iv_id}/start", headers=headers_a)
    q_id = start_res.json()["questions"][0]["question_id"]

    # User B cannot access User A's interview or question
    assert client.get(f"/api/interviews/{iv_id}", headers=headers_b).status_code == 403
    assert client.post(f"/api/interviews/{iv_id}/questions/next", headers=headers_b, json={}).status_code == 403
    assert client.post(
        f"/api/questions/{q_id}/answers",
        headers=headers_b,
        json={"answer_text": "Attempted hijacking"},
    ).status_code == 403
    assert client.post(f"/api/interviews/{iv_id}/end", headers=headers_b).status_code == 403


def test_malformed_ai_json_falls_back_gracefully(client, monkeypatch):
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key")

    with patch.object(gemini_service, "_call_gemini_raw", return_value="{bad json!!!"):
        q_out, used_fb = gemini_service.generate_question(
            role="Python Developer",
            experience_level="Fresher",
            difficulty="Easy",
            interview_type="Technical",
            topics=["Python Core"],
            resume_summary=None,
            job_description=None,
            previous_questions=[],
        )
        assert used_fb is True
        assert len(q_out.question_text) >= 10

        ev_out, score, ev_fb, _ver = gemini_service.evaluate_answer(
            role="Python Developer",
            experience_level="Fresher",
            difficulty="Easy",
            topic="Python Core",
            question_text=q_out.question_text,
            answer_text="Lists are mutable while tuples are immutable.",
        )
        assert ev_fb is True
        assert 0.0 <= score <= 10.0
        assert ev_out.ideal_answer
