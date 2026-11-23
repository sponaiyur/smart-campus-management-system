
from datetime import datetime

from sqlalchemy import (
    ForeignKey,
    String,
    Text,
    DateTime,
    Index,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Complaint(Base):
    __tablename__ = "complaints"

    complaint_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    created_by_student_id: Mapped[int] = mapped_column(
        ForeignKey("students.student_id", ondelete="RESTRICT"),
        nullable=False
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("complaint_categories.category_id"),
        nullable=False
    )

    priority_id: Mapped[int] = mapped_column(
        ForeignKey("complaint_priorities.priority_id"),
        nullable=False
    )

    status_id: Mapped[int] = mapped_column(
        ForeignKey("complaint_statuses.status_id"),
        nullable=False
    )

    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.location_id"),
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    student: Mapped["Student"] = relationship()

    category: Mapped["ComplaintCategory"] = relationship()

    priority: Mapped["ComplaintPriority"] = relationship()

    status: Mapped["ComplaintStatus"] = relationship()

    location: Mapped["Location"] = relationship()

    assignments: Mapped[list["ComplaintAssignment"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="ComplaintAssignment.assigned_at"
    )

    __table_args__ = (
        Index("ix_complaints_status", "status_id"),
        Index("ix_complaints_student", "created_by_student_id"),
        Index("ix_complaints_created_at", "created_at"),
    )
