from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services import complaint_activity
from app.services import complaint_ai
from app.services import complaint_priority


# --------------------------------------------------
# AI PRIORITY CLASSIFICATION
# --------------------------------------------------

def mock_groq_response(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content)
            )
        ]
    )


def test_ai_returns_valid_priority(monkeypatch):
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = (
        mock_groq_response(
            '{"priority_name": "HIGH", '
            '"reasoning": "The electrical fault may be dangerous."}'
        )
    )

    monkeypatch.setattr(
        complaint_ai,
        "Groq",
        lambda **kwargs: mock_client,
    )
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    result = complaint_ai.determine_complaint_priority(
        title="Electrical sparks",
        description="Sparks are coming from a classroom socket.",
        category_name="ELECTRICAL",
    )

    assert result["priority_name"] == "HIGH"
    assert result["reasoning"]
    mock_client.chat.completions.create.assert_called_once()


def test_ai_rejects_invalid_priority(monkeypatch):
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = (
        mock_groq_response(
            '{"priority_name": "URGENT", '
            '"reasoning": "Testing invalid priority."}'
        )
    )

    monkeypatch.setattr(
        complaint_ai,
        "Groq",
        lambda **kwargs: mock_client,
    )
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    with pytest.raises((ValueError, RuntimeError)):
        complaint_ai.determine_complaint_priority(
            title="Test complaint",
            description="Testing invalid model output.",
            category_name="OTHER",
        )


def test_ai_rejects_malformed_json(monkeypatch):
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = (
        mock_groq_response("This is not valid JSON")
    )

    monkeypatch.setattr(
        complaint_ai,
        "Groq",
        lambda **kwargs: mock_client,
    )
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    with pytest.raises((ValueError, RuntimeError)):
        complaint_ai.determine_complaint_priority(
            title="Test complaint",
            description="Testing malformed output.",
            category_name="OTHER",
        )


def test_ai_api_failure_is_propagated(monkeypatch):
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = (
        RuntimeError("Groq API unavailable")
    )

    monkeypatch.setattr(
        complaint_ai,
        "Groq",
        lambda **kwargs: mock_client,
    )
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    with pytest.raises(RuntimeError):
        complaint_ai.determine_complaint_priority(
            title="Test complaint",
            description="Testing API failure.",
            category_name="OTHER",
        )


# --------------------------------------------------
# AI PRIORITY MAPPING AND CATEGORY FALLBACK
# --------------------------------------------------

def test_initial_priority_uses_ai_result(monkeypatch):
    category = SimpleNamespace(category_name="OTHER")
    high_priority = SimpleNamespace(
        priority_id=3,
        priority_name="HIGH",
    )

    db = MagicMock()
    db.get.return_value = category
    db.scalar.return_value = high_priority

    monkeypatch.setattr(
        complaint_priority,
        "determine_complaint_priority",
        lambda **kwargs: {
            "priority_name": "HIGH",
            "reasoning": "The issue requires urgent attention.",
        },
    )

    result = complaint_priority.determine_initial_priority(
        db=db,
        category_id=1,
        title="Water leakage near electrical panel",
        description="Water is leaking near an electrical panel.",
    )

    assert result["priority"] == high_priority
    assert result["source"] == "AI"
    assert result["reasoning"] == (
        "The issue requires urgent attention."
    )


def test_initial_priority_falls_back_to_category_rule(monkeypatch):
    category = SimpleNamespace(category_name="ELECTRICAL")
    high_priority = SimpleNamespace(
        priority_id=3,
        priority_name="HIGH",
    )

    db = MagicMock()
    db.get.return_value = category
    db.scalar.return_value = high_priority

    def raise_ai_error(**kwargs):
        raise RuntimeError("AI service unavailable")

    monkeypatch.setattr(
        complaint_priority,
        "determine_complaint_priority",
        raise_ai_error,
    )

    result = complaint_priority.determine_initial_priority(
        db=db,
        category_id=1,
        title="Electrical issue",
        description="Testing category fallback.",
    )

    assert result["priority"] == high_priority
    assert result["source"] == "CATEGORY_RULE"
    assert result["reasoning"]


def test_invalid_category_is_rejected():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(ValueError, match="Invalid complaint category"):
        complaint_priority.determine_initial_priority(
            db=db,
            category_id=999999,
            title="Test complaint",
            description="Testing invalid category.",
        )


# --------------------------------------------------
# MONGODB ACTIVITY AUDIT EVENT
# --------------------------------------------------

def test_ai_priority_assignment_is_logged(monkeypatch):
    collection = MagicMock()

    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    complaint_activity.log_ai_priority_assigned(
        complaint_id=10,
        actor_user_id=20,
        priority_name="HIGH",
        source="AI",
        reasoning="The reported issue is potentially dangerous.",
    )

    collection.insert_one.assert_called_once()

    event = collection.insert_one.call_args.args[0]

    assert event["complaint_id"] == 10
    assert event["actor_user_id"] == 20
    assert event["event_type"] == "AI_PRIORITY_ASSIGNED"
    assert event["metadata"]["priority"] == "HIGH"
    assert event["metadata"]["source"] == "AI"
    assert event["metadata"]["reasoning"] == (
        "The reported issue is potentially dangerous."
    )


def test_mongodb_logging_failure_is_raised(monkeypatch):
    collection = MagicMock()
    collection.insert_one.side_effect = RuntimeError(
        "MongoDB unavailable"
    )

    monkeypatch.setattr(
        complaint_activity,
        "activity_collection",
        collection,
    )

    with pytest.raises(RuntimeError, match="MongoDB unavailable"):
        complaint_activity.log_ai_priority_assigned(
            complaint_id=10,
            actor_user_id=20,
            priority_name="HIGH",
            source="AI",
            reasoning="Testing MongoDB failure.",
        )