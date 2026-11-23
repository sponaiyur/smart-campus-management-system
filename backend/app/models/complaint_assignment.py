
from datetime import datetime

from sqlalchemy import (
    ForeignKey,
    DateTime,
    Index,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ComplaintAssignment(Base):
    __tablename__ = "complaint_assignments"

    assignment_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.complaint_id", ondelete="CASCADE"),
        nullable=False
    )

    assignee_staff_id: Mapped[int] = mapped_column(
        ForeignKey("staff.staff_id", ondelete="RESTRICT"),
        nullable=False
    )

    assigned_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    unassigned_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    complaint: Mapped["Complaint"] = relationship(
        back_populates="assignments"
    )

    assignee: Mapped["Staff"] = relationship()

    assigned_by: Mapped["User"] = relationship(
        foreign_keys=[assigned_by_user_id]
    )

    __table_args__ = (
        Index("ix_assignment_complaint", "complaint_id"),
        Index("ix_assignment_staff", "assignee_staff_id"),
    )
