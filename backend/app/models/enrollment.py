
from sqlalchemy import (
    ForeignKey,
    String,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Enrollment(Base):
    __tablename__ = "enrollments"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "offering_id",
            name="uq_student_offering"
        ),
    )

    enrollment_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.student_id", ondelete="RESTRICT"),
        nullable=False
    )

    offering_id: Mapped[int] = mapped_column(
        ForeignKey("course_offerings.offering_id", ondelete="RESTRICT"),
        nullable=False
    )

    enrollment_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ACTIVE"
    )

    student: Mapped["Student"] = relationship(
        back_populates="enrollments"
    )

    offering: Mapped["CourseOffering"] = relationship(
        back_populates="enrollments"
    )
