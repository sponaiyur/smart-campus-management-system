
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.complaint_category import ComplaintCategory
from app.models.complaint_priority import ComplaintPriority

# v1 - Category-based priority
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
) -> ComplaintPriority:
    category = db.get(ComplaintCategory, category_id)

    if category is None:
        raise ValueError("Invalid complaint category")

    priority_name = CATEGORY_PRIORITY_RULES.get(
        category.category_name.upper(),
        "MEDIUM",
    )

    priority = db.scalar(
        select(ComplaintPriority).where(
            ComplaintPriority.priority_name == priority_name
        )
    )

    if priority is None:
        raise RuntimeError(
            f"Priority '{priority_name}' not found. Check seed data."
        )

    return priority
