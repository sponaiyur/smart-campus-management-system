from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Complaint,
    ComplaintStatus,
    Location,
    Student,
    User,
)

from app.schemas.complaint import ComplaintCreate
from app.services.complaint_priority import determine_initial_priority


def create_complaint(
    db: Session,
    complaint_data: ComplaintCreate,
    current_user: User,
) -> Complaint:
    # Resolve the authenticated user to their student profile.
    student = db.scalar(
        select(Student).where(
            Student.user_id == current_user.user_id
        )
    )

    if student is None:
        raise ValueError("Student profile not found")

    # Validate the supplied location.
    location = db.get(Location, complaint_data.location_id)

    if location is None:
        raise ValueError("Invalid complaint location")

    # Determine priority using AI, with category-rule fallback.
    priority_result = determine_initial_priority(
        db=db,
        category_id=complaint_data.category_id,
        title=complaint_data.title,
        description=complaint_data.description,
    )

    priority = priority_result["priority"]

    status = db.scalar(
        select(ComplaintStatus).where(
            ComplaintStatus.status_name == "OPEN"
        )
    )

    if status is None:
        raise RuntimeError("OPEN status not found in seed data")

    complaint = Complaint(
        created_by_student_id=student.student_id,
        category_id=complaint_data.category_id,
        priority_id=priority.priority_id,
        status_id=status.status_id,
        location_id=complaint_data.location_id,
        title=complaint_data.title,
        description=complaint_data.description,
    )

    try:
        db.add(complaint)
        db.commit()
        db.refresh(complaint)
    except Exception:
        db.rollback()
        raise

    # Transient metadata for MongoDB activity logging.
    # These are Python attributes, not persisted MySQL columns.
    complaint._priority_assignment = {
        "source": priority_result["source"],
        "reasoning": priority_result["reasoning"],
        "priority_name": priority.priority_name,
    }

    return complaint


def get_student_complaints(
    db: Session,
    current_user: User,
) -> list[Complaint]:
    student = db.scalar(
        select(Student).where(
            Student.user_id == current_user.user_id
        )
    )

    if student is None:
        raise ValueError("Student profile not found")

    return list(
        db.scalars(
            select(Complaint)
            .where(Complaint.created_by_student_id == student.student_id)
            .order_by(Complaint.created_at.desc())
        ).all()
    )


def get_complaint_by_id(
    db: Session,
    complaint_id: int,
) -> Complaint | None:
    return db.get(Complaint, complaint_id)