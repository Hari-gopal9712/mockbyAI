from app.services.communication_coach import analyze_communication_delivery


def _register_and_headers(client, email: str):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Fresher Candidate",
            "email": email,
            "password": "password123",
            "experience_level": "Fresher",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_communication_delivery_analyzer():
    filler_heavy = (
        "Um, like, basically I worked on a project and, uh, you know, "
        "actually it was good."
    )
    metrics = analyze_communication_delivery(filler_heavy)
    assert metrics.filler_word_count >= 4
    assert metrics.conciseness_label == "Too Brief"

    structured = (
        "First, during my final-year project, our API had slow search queries. "
        "For example, a product lookup took three seconds. Therefore, I added a composite "
        "database index and benchmarked the query plan. As a result, response time dropped "
        "under 80 milliseconds and our demo passed cleanly."
    )
    good = analyze_communication_delivery(structured)
    assert good.filler_word_count == 0
    assert good.has_structure_cues is True
    assert good.conciseness_label == "Well-Paced"


def test_communication_interview_flow_and_coach_metrics(client):
    headers = _register_and_headers(client, "comm_fresher@example.com")

    create_res = client.post(
        "/api/interviews",
        headers=headers,
        json={
            "role": "Software Engineer",
            "experience_level": "Fresher",
            "difficulty": "Easy",
            "interview_type": "Communication",
            "duration": 15,
            "topics": ["Self-Introduction & Clarity"],
        },
    )
    assert create_res.status_code == 201
    iv_id = create_res.json()["interview_id"]

    start_res = client.post(f"/api/interviews/{iv_id}/start", headers=headers)
    assert start_res.status_code == 200
    q1 = start_res.json()["questions"][0]
    assert q1["question_type"] == "communication"

    ans_res = client.post(
        f"/api/questions/{q1['question_id']}/answers",
        headers=headers,
        json={
            "answer_text": (
                "First, I recently completed my degree in Computer Science. For example, "
                "I built a REST API project using Python and SQL where I learned automated testing. "
                "Because I enjoy backend problem solving, I am excited to contribute in this role."
            )
        },
    )
    assert ans_res.status_code == 201
    ans_body = ans_res.json()
    assert ans_body["communication_metrics"]["has_structure_cues"] is True

    eval_res = client.post(f"/api/answers/{ans_body['answer_id']}/evaluate", headers=headers)
    assert eval_res.status_code == 200
    eval_body = eval_res.json()
    assert eval_body["communication_metrics"] is not None
    assert eval_body["communication_metrics"]["word_count"] > 20
    assert eval_body["evaluation"]["score"] > 0


def test_fresher_campus_interview_lifecycle(client):
    headers = _register_and_headers(client, "campus@example.com")

    create_res = client.post(
        "/api/interviews",
        headers=headers,
        json={
            "role": "Java Developer",
            "experience_level": "Fresher",
            "difficulty": "Easy",
            "interview_type": "Fresher Campus",
            "duration": 30,
            "topics": ["Project Ownership", "Fresher CS Fundamentals"],
        },
    )
    assert create_res.status_code == 201
    iv_id = create_res.json()["interview_id"]

    start_res = client.post(f"/api/interviews/{iv_id}/start", headers=headers)
    assert start_res.status_code == 200
    q1 = start_res.json()["questions"][0]
    assert q1["question_type"] in {"fresher", "communication", "hr", "conceptual"}

    ans_res = client.post(
        f"/api/questions/{q1['question_id']}/answers",
        headers=headers,
        json={
            "answer_text": (
                "In my academic project, the main problem was slow inventory updates. "
                "My specific contribution was designing the database schema and REST endpoints. "
                "As a result, our test suite verified zero duplicate orders."
            )
        },
    )
    assert ans_res.status_code == 201
    client.post(f"/api/answers/{ans_res.json()['answer_id']}/evaluate", headers=headers)

    end_res = client.post(f"/api/interviews/{iv_id}/end", headers=headers)
    assert end_res.status_code == 200
    assert end_res.json()["overall_score"] > 0
