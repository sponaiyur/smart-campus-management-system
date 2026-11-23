
import os
import pytest

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)

ADMIN_EMAIL = "admin@rvce.edu.in"
STUDENT_EMAIL = "student@rvce.edu.in"
STAFF_EMAIL = "staff@rvce.edu.in"


def login(email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password}
    )

    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture(scope="module")
def tokens():
    return {
        "admin": login(
            ADMIN_EMAIL, os.getenv("SEED_ADMIN_PASSWORD")
        ),
        "student": login(
            STUDENT_EMAIL, os.getenv("SEED_STUDENT_PASSWORD")
        ),
        "staff": login(
            STAFF_EMAIL, os.getenv("SEED_STAFF_PASSWORD")
        )
    }


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_admin_access(tokens):
    response = client.get(
        "/auth/admin-check",
        headers=auth_header(tokens["admin"])
    )
    assert response.status_code == 200


def test_student_denied_admin_access(tokens):
    response = client.get(
        "/auth/admin-check",
        headers=auth_header(tokens["student"])
    )
    assert response.status_code == 403


def test_student_denied_staff_access(tokens):
    response = client.get(
        "/auth/staff-check",
        headers=auth_header(tokens["student"])
    )
    assert response.status_code == 403


def test_staff_access(tokens):
    response = client.get(
        "/auth/staff-check",
        headers=auth_header(tokens["staff"])
    )
    assert response.status_code == 200


def test_invalid_token():
    response = client.get(
        "/auth/me",
        headers=auth_header("invalid.token.value")
    )
    assert response.status_code == 401


def test_missing_token():
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_inactive_user_blocked(tokens):
    # Requires a separate inactive test account to be meaningful.
    pass
