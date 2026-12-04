
import pytest

from sqlalchemy import select

from app.models import (
    ComplaintCategory,
    Location,
    Staff,
    Student,
    User,
)
from app.core.security import create_access_token
from app.routers import complaints as complaint_router


@pytest.fixture(autouse=True)
def isolate_mongodb(monkeypatch):
    """Prevent tests from writing permanent events to MongoDB."""

    monkeypatch.setattr(
        complaint_router,
        "log_complaint_created",
        lambda **kwargs: None,
    )

    monkeypatch.setattr(
        complaint_router,
        "log_assignment_changed",
        lambda **kwargs: None,
    )

    monkeypatch.setattr(
        complaint_router,
        "log_status_changed",
        lambda **kwargs: None,
    )

    monkeypatch.setattr(
        complaint_router,
        "get_complaint_activity",
        lambda complaint_id: [],
    )


@pytest.fixture
def lookup_ids(db):
    category = db.scalar(select(ComplaintCategory))
    location = db.scalar(select(Location))

    assert category is not None, "No complaint categories seeded"
    assert location is not None, "No locations seeded"

    return {
        "category_id": category.category_id,
        "location_id": location.location_id,
    }


def create_complaint(client, headers, lookup_ids):
    response = client.post(
        "/complaints/",
        headers=headers,
        json={
            "title": "Test complaint",
            "description": "This is a test complaint description.",
            "category_id": lookup_ids["category_id"],
            "location_id": lookup_ids["location_id"],
        },
    )

    assert response.status_code == 201, response.text
    return response.json()


# --------------------------------------------------
# COMPLAINT CREATION AND RETRIEVAL
# --------------------------------------------------

def test_student_can_create_complaint(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    assert complaint["complaint_id"] > 0
    assert complaint["created_by_student_id"] > 0
    assert complaint["priority_id"] > 0
    assert complaint["status_id"] > 0


def test_student_can_list_own_complaints(
    client, auth_headers, lookup_ids
):
    created = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.get(
        "/complaints/my",
        headers=auth_headers["student"],
    )

    assert response.status_code == 200

    complaint_ids = {
        complaint["complaint_id"]
        for complaint in response.json()
    }

    assert created["complaint_id"] in complaint_ids


def test_staff_can_retrieve_complaint(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}",
        headers=auth_headers["staff"],
    )

    assert response.status_code == 200


def test_admin_can_retrieve_complaint(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}",
        headers=auth_headers["admin"],
    )

    assert response.status_code == 200


def test_student_cannot_retrieve_another_students_complaint(
    client, auth_headers, lookup_ids, db
):
    owner = db.scalar(
        select(User).where(
            User.email == "student@rvce.edu.in"
        )
    )
    assert owner is not None

    other_student = db.scalar(
        select(Student).where(
            Student.user_id != owner.user_id
        )
    )

    if other_student is None:
        pytest.skip("A second student account is required")

    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    other_student_token = create_access_token(
        other_student.user_id
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}",
        headers={
            "Authorization": f"Bearer {other_student_token}"
        },
    )

    assert response.status_code == 403

def test_student_can_retrieve_own_complaint(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}",
        headers=auth_headers["student"],
    )

    assert response.status_code == 200
    assert response.json()["complaint_id"] == complaint["complaint_id"]


def test_invalid_category_rejected(
    client, auth_headers, lookup_ids
):
    response = client.post(
        "/complaints/",
        headers=auth_headers["student"],
        json={
            "title": "Invalid category",
            "description": "Testing an invalid category.",
            "category_id": 999999,
            "location_id": lookup_ids["location_id"],
        },
    )

    assert response.status_code == 400


def test_invalid_location_rejected(
    client, auth_headers, lookup_ids
):
    response = client.post(
        "/complaints/",
        headers=auth_headers["student"],
        json={
            "title": "Invalid location",
            "description": "Testing an invalid location.",
            "category_id": lookup_ids["category_id"],
            "location_id": 999999,
        },
    )

    assert response.status_code == 400


def test_invalid_complaint_id_returns_404(
    client, auth_headers
):
    response = client.get(
        "/complaints/999999",
        headers=auth_headers["staff"],
    )

    assert response.status_code == 404


def test_invalid_request_body_returns_422(
    client, auth_headers
):
    response = client.post(
        "/complaints/",
        headers=auth_headers["student"],
        json={"title": "X"},
    )

    assert response.status_code == 422


# --------------------------------------------------
# ASSIGNMENT AND REASSIGNMENT
# --------------------------------------------------

def test_staff_can_assign_complaint(
    client, auth_headers, lookup_ids, db
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    staff = db.scalar(select(Staff))
    assert staff is not None

    response = client.post(
        f"/complaints/{complaint['complaint_id']}/assign",
        headers=auth_headers["staff"],
        json={"staff_id": staff.staff_id},
    )

    assert response.status_code == 200
    assert response.json()["assignee_staff_id"] == staff.staff_id


def test_duplicate_assignment_does_not_create_history(
    client, auth_headers, lookup_ids, db
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    staff = db.scalar(select(Staff))
    assert staff is not None

    url = f"/complaints/{complaint['complaint_id']}/assign"

    first = client.post(
        url,
        headers=auth_headers["staff"],
        json={"staff_id": staff.staff_id},
    )

    second = client.post(
        url,
        headers=auth_headers["staff"],
        json={"staff_id": staff.staff_id},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["assignment_id"] == second.json()["assignment_id"]

    history = client.get(
        f"/complaints/{complaint['complaint_id']}/assignments",
        headers=auth_headers["staff"],
    )

    assert history.status_code == 200
    assert len(history.json()) == 1


def test_reassignment_preserves_history(
    client, auth_headers, lookup_ids, db
):
    staff_members = list(
        db.scalars(select(Staff).limit(2)).all()
    )

    if len(staff_members) < 2:
        pytest.skip("Two staff records are required for reassignment")

    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    url = f"/complaints/{complaint['complaint_id']}/assign"

    for staff in staff_members:
        response = client.post(
            url,
            headers=auth_headers["staff"],
            json={"staff_id": staff.staff_id},
        )
        assert response.status_code == 200

    history = client.get(
        f"/complaints/{complaint['complaint_id']}/assignments",
        headers=auth_headers["staff"],
    )

    assert history.status_code == 200
    assert len(history.json()) == 2

    assert history.json()[0]["unassigned_at"] is not None
    assert history.json()[1]["unassigned_at"] is None


def test_student_cannot_assign_complaint(
    client, auth_headers, lookup_ids, db
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    staff = db.scalar(select(Staff))
    assert staff is not None

    response = client.post(
        f"/complaints/{complaint['complaint_id']}/assign",
        headers=auth_headers["student"],
        json={"staff_id": staff.staff_id},
    )

    assert response.status_code == 403


# --------------------------------------------------
# STATUS TRANSITIONS
# --------------------------------------------------

def test_valid_status_lifecycle(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    url = f"/complaints/{complaint['complaint_id']}/status"

    # OPEN -> IN_PROGRESS
    response = client.patch(
        url,
        headers=auth_headers["staff"],
        json={"status_name": "IN_PROGRESS"},
    )

    assert response.status_code == 200
    assert response.json()["resolved_at"] is None

    # IN_PROGRESS -> RESOLVED
    response = client.patch(
        url,
        headers=auth_headers["staff"],
        json={"status_name": "RESOLVED"},
    )

    assert response.status_code == 200
    assert response.json()["resolved_at"] is not None

    # RESOLVED -> IN_PROGRESS (reopening)
    response = client.patch(
        url,
        headers=auth_headers["staff"],
        json={"status_name": "IN_PROGRESS"},
    )

    assert response.status_code == 200
    assert response.json()["resolved_at"] is None


def test_invalid_status_transition_rejected(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.patch(
        f"/complaints/{complaint['complaint_id']}/status",
        headers=auth_headers["staff"],
        json={"status_name": "RESOLVED"},
    )

    assert response.status_code == 400


def test_student_cannot_change_status(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.patch(
        f"/complaints/{complaint['complaint_id']}/status",
        headers=auth_headers["student"],
        json={"status_name": "IN_PROGRESS"},
    )

    assert response.status_code == 403


# --------------------------------------------------
# ACTIVITY TIMELINE
# --------------------------------------------------

def test_staff_can_retrieve_activity(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}/activity",
        headers=auth_headers["staff"],
    )

    assert response.status_code == 200
    assert response.json() == []


def test_student_can_retrieve_own_activity(
    client, auth_headers, lookup_ids
):
    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}/activity",
        headers=auth_headers["student"],
    )

    assert response.status_code == 200



def test_student_cannot_retrieve_another_students_activity(
    client, auth_headers, lookup_ids, db
):
    owner = db.scalar(
        select(User).where(
            User.email == "student@rvce.edu.in"
        )
    )
    assert owner is not None

    other_student = db.scalar(
        select(Student).where(
            Student.user_id != owner.user_id
        )
    )

    if other_student is None:
        pytest.skip("A second student account is required")

    complaint = create_complaint(
        client,
        auth_headers["student"],
        lookup_ids,
    )

    other_student_token = create_access_token(
        other_student.user_id
    )

    response = client.get(
        f"/complaints/{complaint['complaint_id']}/activity",
        headers={
            "Authorization": f"Bearer {other_student_token}"
        },
    )

    assert response.status_code == 403


def test_nonexistent_complaint_activity_returns_404(
    client, auth_headers
):
    response = client.get(
        "/complaints/999999/activity",
        headers=auth_headers["staff"],
    )

    assert response.status_code == 404


def test_missing_token_returns_401(client):
    response = client.get("/complaints/my")
    assert response.status_code == 401
