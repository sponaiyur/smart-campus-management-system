
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Complaint, ComplaintStatus


ALLOWED_TRANSITIONS = {
    "OPEN": {"IN_PROGRESS"},
    "IN_PROGRESS": {"RESOLVED"},
    "RESOLVED": {"IN_PROGRESS"},
}


def update_complaint_status(
    db: Session,
    complaint_id: int,
    new_status_name: str,
) -> tuple[Complaint, str]:

    try:
        complaint = db.scalar(
            select(Complaint)
            .where(Complaint.complaint_id == complaint_id)
            .with_for_update()
        )

        if complaint is None:
            raise ValueError("Complaint not found")

        current_status = db.get(
            ComplaintStatus,
            complaint.status_id,
        )

        if current_status is None:
            raise RuntimeError("Current complaint status not found")

        current_name = current_status.status_name.upper()

        if new_status_name not in ALLOWED_TRANSITIONS.get(
            current_name, set()
        ):
            raise ValueError(
                f"Invalid status transition: "
                f"{current_name} -> {new_status_name}"
            )

        new_status = db.scalar(
            select(ComplaintStatus).where(
                ComplaintStatus.status_name == new_status_name
            )
        )

        if new_status is None:
            raise RuntimeError(
                f"Status '{new_status_name}' not found in seed data"
            )

        complaint.status_id = new_status.status_id

        # Your SQLAlchemy DateTime columns are timezone-naive.
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        if new_status_name == "RESOLVED":
            complaint.resolved_at = now
        else:
            complaint.resolved_at = None

        db.commit()
        db.refresh(complaint)

        return complaint, current_name

    except Exception:
        db.rollback()
        raise
