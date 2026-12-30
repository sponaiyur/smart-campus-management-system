import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.complaint_category import ComplaintCategory
from app.models.complaint_priority import ComplaintPriority
from app.services.complaint_ai import determine_complaint_priority


logger = logging.getLogger(__name__)


# Existing category-based fallback rules.
CATEGORY_PRIORITY_RULES = {
    "ELECTRICAL": "HIGH",
    "PLUMBING": "MEDIUM",
    "CLEANLINESS": "LOW",
    "NETWORK": "MEDIUM",
    "INFRASTRUCTURE": "MEDIUM",
    "EQUIPMENT": "MEDIUM",
    "OTHER": "MEDIUM",
}


def determine_initial_priority(
    db: Session,
    category_id: int,
    title: str,
    description: str,
) -> dict:
    """
    Determine initial complaint priority using AI.

    Falls back to category-based rules if AI classification fails.

    Returns:
        {
            "priority": ComplaintPriority,
            "source": "AI" | "CATEGORY_RULE",
            "reasoning": str
        }
    """

    category = db.get(ComplaintCategory, category_id)

    if category is None:
        raise ValueError("Invalid complaint category")

    category_name = category.category_name.upper()

    # Attempt AI-based priority classification.
    try:
        ai_result = determine_complaint_priority(
            title=title,
            description=description,
            category_name=category_name,
        )

        priority_name = ai_result["priority_name"]
        reasoning = ai_result.get("reasoning", "")

        priority = db.scalar(
            select(ComplaintPriority).where(
                ComplaintPriority.priority_name == priority_name
            )
        )

        if priority is None:
            raise ValueError(
                f"Priority '{priority_name}' not found in database"
            )

        return {
            "priority": priority,
            "source": "AI",
            "reasoning": reasoning,
        }

    except Exception:
        logger.exception(
            "AI priority classification failed for category '%s'. "
            "Using category-based fallback.",
            category_name,
        )

    # Fallback to the existing category-based rules.
    fallback_priority_name = CATEGORY_PRIORITY_RULES.get(
        category_name,
        "MEDIUM",
    )

    priority = db.scalar(
        select(ComplaintPriority).where(
            ComplaintPriority.priority_name == fallback_priority_name
        )
    )

    if priority is None:
        raise RuntimeError(
            f"Priority '{fallback_priority_name}' not found. "
            "Check priority seed data."
        )

    return {
        "priority": priority,
        "source": "CATEGORY_RULE",
        "reasoning": (
            f"AI classification was unavailable. "
            f"Priority assigned using the category-based rule "
            f"for {category_name}."
        ),
    }