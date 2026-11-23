
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Complaint, ComplaintAssignment, Staff
from datetime import datetime, timezone


def assign_complaint(
    db: Session,
    complaint_id: int,
    staff_id: int,
    actor_user_id: int,
) -> tuple[ComplaintAssignment, str | None, int | None]:

    try:
        complaint = db.scalar(
            select(Complaint)
            .where(Complaint.complaint_id == complaint_id)
            .with_for_update()
        )

        if complaint is None:
            raise ValueError("Complaint not found")

        staff = db.get(Staff, staff_id)

        if staff is None:
            raise ValueError("Staff member not found")

        active_assignment = db.scalar(
            select(ComplaintAssignment).where(
                ComplaintAssignment.complaint_id == complaint_id,
                ComplaintAssignment.unassigned_at.is_(None),
            )
        )

        if (
            active_assignment
            and active_assignment.assignee_staff_id == staff_id
        ):
            return active_assignment, None, None

        previous_staff_id = None

        if active_assignment:
            previous_staff_id = active_assignment.assignee_staff_id
            active_assignment.unassigned_at = datetime.now(timezone.utc)

        new_assignment = ComplaintAssignment(
            complaint_id=complaint_id,
            assignee_staff_id=staff_id,
            assigned_by_user_id=actor_user_id,
        )

        db.add(new_assignment)
        db.commit()
        db.refresh(new_assignment)

        event_type = (
            "COMPLAINT_REASSIGNED"
            if previous_staff_id is not None
            else "COMPLAINT_ASSIGNED"
        )

        return new_assignment, event_type, previous_staff_id

    except Exception:
        db.rollback()
        raise


def get_assignment_history(
    db: Session,
    complaint_id: int,
) -> list[ComplaintAssignment]:

    complaint = db.get(Complaint, complaint_id)

    if complaint is None:
        raise ValueError("Complaint not found")

    return list(
        db.scalars(
            select(ComplaintAssignment)
            .where(ComplaintAssignment.complaint_id == complaint_id)
            .order_by(ComplaintAssignment.assigned_at.asc())
        ).all()
    )
