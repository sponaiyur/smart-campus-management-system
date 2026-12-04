
from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CourseOffering(Base):
    __tablename__ = "course_offerings"

    __table_args__ = (
        UniqueConstraint(
            "course_id",
            "academic_year",
            "semester",
            "section",
            name="uq_course_offering"
        ),
        CheckConstraint(
            "semester BETWEEN 1 AND 8",
            name="ck_course_offering_semester"
        ),
    )

    offering_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.course_id", ondelete="RESTRICT"),
        nullable=False
    )

    academic_year: Mapped[str] = mapped_column(
        String(9),
        nullable=False
    )

    semester: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    section: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    instructor_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff.staff_id", ondelete="SET NULL"),
        nullable=True
    )

    course: Mapped["Course"] = relationship(
        back_populates="offerings"
    )

    instructor: Mapped["Staff | None"] = relationship(
        back_populates="course_offerings"
    )

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="offering"
    )

    timetable_slots: Mapped[list["TimetableSlot"]] = relationship(
        back_populates="offering"
    )
