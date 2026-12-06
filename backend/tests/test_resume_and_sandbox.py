from io import BytesIO
from reportlab.pdfgen import canvas


def _make_pdf_bytes(lines):
    buf = BytesIO()
    c = canvas.Canvas(buf)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


def _register_headers(client, email: str):
    res = client.post(
        "/api/auth/register",
        json={"name": "Dev Candidate", "email": email, "password": "password123"},
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_resume_upload_validation_and_skill_gap(client):
    headers = _register_headers(client, "resume@example.com")

    # Reject non-PDF
    bad_ext = client.post(
        "/api/resumes",
        headers=headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Reject fake PDF header
    bad_magic = client.post(
        "/api/resumes",
        headers=headers,
        files={"file": ("fake.pdf", b"NOTAPDF", "application/pdf")},
    )
    assert bad_magic.status_code == 400

    # Reject oversized PDF (> 5 MB)
    big_pdf = b"%PDF-1.4\n" + (b"0" * (6 * 1024 * 1024))
    oversized = client.post(
        "/api/resumes",
        headers=headers,
        files={"file": ("big.pdf", big_pdf, "application/pdf")},
    )
    assert oversized.status_code == 413

    # Valid PDF extraction without hallucinating unmentioned skills
    pdf_bytes = _make_pdf_bytes([
        "Asha Sharma - Python Developer",
        "Education: B.Tech Computer Science",
        "Skills: Python, FastAPI, SQL, Pytest",
        "Project: Built REST API services using FastAPI and MySQL",
    ])
    ok = client.post(
        "/api/resumes",
        headers=headers,
        files={"file": ("asha_resume.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": "Looking for Python, FastAPI, Docker, and Kubernetes skills."},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert "Python" in body["detected_skills"]
    assert "FastAPI" in body["detected_skills"]
    assert "Docker" not in body["detected_skills"]
    assert "Docker" in body["skill_gaps"]
    assert "Kubernetes" in body["skill_gaps"]


def test_sandboxed_code_execution_and_isolation(client):
    headers = _register_headers(client, "coder@example.com")

    # Passing solution
    ok_res = client.post(
        "/api/code/execute",
        headers=headers,
        json={
            "language": "python",
            "code": "a, b = map(int, input().split())\nprint(a + b)\n",
            "test_cases": [
                {"input": "2 3", "expected_output": "5"},
                {"input": "10 20", "expected_output": "30"},
            ],
        },
    )
    assert ok_res.status_code == 200
    data = ok_res.json()
    assert data["compiled"] is True
    assert data["passed_count"] == 2
    assert data["total_count"] == 2

    # Blocked imports / filesystem access
    sec_res = client.post(
        "/api/code/execute",
        headers=headers,
        json={
            "language": "python",
            "code": "import os\nprint(os.environ)\n",
            "test_cases": [{"input": "", "expected_output": ""}],
        },
    )
    assert sec_res.status_code == 200
    sec_data = sec_res.json()
    assert sec_data["passed_count"] == 0
    assert "disabled" in (sec_data["results"][0]["error"] or "").lower()

    # Timeout protection
    loop_res = client.post(
        "/api/code/execute",
        headers=headers,
        json={
            "language": "python",
            "code": "while True:\n    pass\n",
            "test_cases": [{"input": "", "expected_output": ""}],
        },
    )
    assert loop_res.status_code == 200
    loop_data = loop_res.json()
    assert loop_data["timed_out"] is True
    assert loop_data["passed_count"] == 0
