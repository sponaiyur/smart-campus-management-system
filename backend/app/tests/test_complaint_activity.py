
from datetime import datetime, timezone

from app.services import complaint_activity


class FakeCollection:
    def __init__(self):
        self.inserted = []
        self.documents = []

    def insert_one(self, document):
        self.inserted.append(document)

    def find(self, query, projection):
        assert projection == {"_id": 0}
        assert "complaint_id" in query
        return FakeCursor(self.documents)


class FakeCursor:
    def __init__(self, documents):
        self.documents = documents
        self.sort_field = None
        self.sort_direction = None

    def sort(self, field, direction):
        self.sort_field = field
        self.sort_direction = direction

        self.documents.sort(
            key=lambda event: event[field],
            reverse=(direction == -1),
        )

        return self

    def __iter__(self):
        return iter(self.documents)


def test_log_complaint_created(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    complaint_activity.log_complaint_created(1, 2)

    event = collection.inserted[0]

    assert event["complaint_id"] == 1
    assert event["actor_user_id"] == 2
    assert event["event_type"] == "COMPLAINT_CREATED"
    assert isinstance(event["timestamp"], datetime)


def test_log_assignment_changed(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    complaint_activity.log_assignment_changed(
        complaint_id=1,
        actor_user_id=2,
        event_type="COMPLAINT_REASSIGNED",
        new_staff_id=5,
        previous_staff_id=4,
    )

    event = collection.inserted[0]

    assert event["event_type"] == "COMPLAINT_REASSIGNED"
    assert event["metadata"]["new_staff_id"] == 5
    assert event["metadata"]["previous_staff_id"] == 4


def test_log_status_changed(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    complaint_activity.log_status_changed(
        complaint_id=1,
        actor_user_id=2,
        old_status="IN_PROGRESS",
        new_status="RESOLVED",
    )

    event = collection.inserted[0]

    assert event["event_type"] == "COMPLAINT_STATUS_CHANGED"
    assert event["metadata"]["old_status"] == "IN_PROGRESS"
    assert event["metadata"]["new_status"] == "RESOLVED"


def test_get_complaint_activity_sorted_chronologically(
    monkeypatch,
):
    collection = FakeCollection()

    collection.documents = [
        {
            "complaint_id": 1,
            "event_type": "RESOLVED",
            "timestamp": datetime(2026, 11, 23, 12, tzinfo=timezone.utc),
        },
        {
            "complaint_id": 1,
            "event_type": "CREATED",
            "timestamp": datetime(2026, 11, 23, 10, tzinfo=timezone.utc),
        },
    ]

    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    events = complaint_activity.get_complaint_activity(1)

    assert len(events) == 2
    assert events[0]["event_type"] == "CREATED"
    assert events[1]["event_type"] == "RESOLVED"


def test_get_empty_complaint_activity(monkeypatch):
    collection = FakeCollection()
    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    assert complaint_activity.get_complaint_activity(999) == []
