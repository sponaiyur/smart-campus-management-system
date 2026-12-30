import logging
from datetime import datetime, timezone

from app.database.connections import mongo_db

logger = logging.getLogger(__name__)

activity_collection = mongo_db["complaint_activity"]


def log_complaint_created(
    complaint_id: int,
    actor_user_id: int,
) -> None:
    event = {
        "complaint_id": complaint_id,
        "event_type": "COMPLAINT_CREATED",
        "actor_user_id": actor_user_id,
        "timestamp": datetime.now(timezone.utc),
        "metadata": {
            "description": "Complaint submitted",
        },
    }

    activity_collection.insert_one(event)


def log_ai_priority_assigned(
    complaint_id: int,
    actor_user_id: int,
    priority_name: str,
    source: str,
    reasoning: str,
) -> None:
    """
    Record the initial complaint priority assignment in MongoDB.
    """

    event = {
        "complaint_id": complaint_id,
        "event_type": "AI_PRIORITY_ASSIGNED",
        "actor_user_id": actor_user_id,
        "timestamp": datetime.now(timezone.utc),
        "metadata": {
            "priority": priority_name,
            "source": source,
            "reasoning": reasoning,
        },
    }

    activity_collection.insert_one(event)


def log_assignment_changed(
    complaint_id: int,
    actor_user_id: int,
    event_type: str,
    new_staff_id: int,
    previous_staff_id: int | None = None,
) -> None:
    event = {
        "complaint_id": complaint_id,
        "event_type": event_type,
        "actor_user_id": actor_user_id,
        "timestamp": datetime.now(timezone.utc),
        "metadata": {
            "new_staff_id": new_staff_id,
            "previous_staff_id": previous_staff_id,
        },
    }

    activity_collection.insert_one(event)


def log_status_changed(
    complaint_id: int,
    actor_user_id: int,
    old_status: str,
    new_status: str,
) -> None:
    event = {
        "complaint_id": complaint_id,
        "event_type": "COMPLAINT_STATUS_CHANGED",
        "actor_user_id": actor_user_id,
        "timestamp": datetime.now(timezone.utc),
        "metadata": {
            "old_status": old_status,
            "new_status": new_status,
        },
    }

    activity_collection.insert_one(event)


def get_complaint_activity(complaint_id: int) -> list[dict]:
    events = activity_collection.find(
        {"complaint_id": complaint_id},
        {"_id": 0},
    ).sort("timestamp", 1)

    return list(events)