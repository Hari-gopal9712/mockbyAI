from app.models.entities import User


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_rejects_invalid_and_duplicate_email(client, db_session):
    bad = client.post(
        "/api/auth/register",
        json={"name": "Asha", "email": "not-an-email", "password": "password123"},
    )
    assert bad.status_code == 422

    ok = client.post(
        "/api/auth/register",
        json={"name": "Asha", "email": "asha@example.com", "password": "password123"},
    )
    assert ok.status_code == 201
    data = ok.json()
    assert data["access_token"]
    assert data["user"]["email"] == "asha@example.com"

    # Password stored hashed, not plaintext
    user = db_session.query(User).filter(User.email == "asha@example.com").first()
    assert user is not None
    assert user.password_hash != "password123"
    assert user.password_hash.startswith("$2")

    dup = client.post(
        "/api/auth/register",
        json={"name": "Asha Two", "email": "ASHA@example.com", "password": "password123"},
    )
    assert dup.status_code == 409


def test_protected_routes_require_auth(client):
    res = client.get("/api/users/me")
    assert res.status_code == 401


def test_login_and_profile_update(client):
    client.post(
        "/api/auth/register",
        json={"name": "Ravi", "email": "ravi@example.com", "password": "secretpassword"},
    )

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "ravi@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    login_res = client.post(
        "/api/auth/login",
        json={"email": "ravi@example.com", "password": "secretpassword"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["name"] == "Ravi"

    updated = client.put(
        "/api/users/me",
        headers=headers,
        json={
            "name": "Ravi Kumar",
            "target_role": "Java Developer",
            "skills": ["Java", "Spring Boot", "SQL"],
            "experience_level": "1-3 years",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["name"] == "Ravi Kumar"
    assert body["profile"]["target_role"] == "Java Developer"
    assert body["profile"]["skills"] == ["Java", "Spring Boot", "SQL"]
    assert body["profile"]["experience_level"] == "1-3 years"


def test_password_reset_flow(client):
    client.post(
        "/api/auth/register",
        json={"name": "Neha", "email": "neha@example.com", "password": "oldpassword1"},
    )
    req_res = client.post(
        "/api/auth/password-reset/request",
        json={"email": "neha@example.com"},
    )
    assert req_res.status_code == 200
    reset_token = req_res.json()["dev_reset_token"]
    assert reset_token

    confirm_res = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "newpassword2"},
    )
    assert confirm_res.status_code == 200

    old_login = client.post(
        "/api/auth/login",
        json={"email": "neha@example.com", "password": "oldpassword1"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"email": "neha@example.com", "password": "newpassword2"},
    )
    assert new_login.status_code == 200
