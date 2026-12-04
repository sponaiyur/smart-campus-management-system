
from sqlalchemy import ForeignKey, String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.database.base import Base


class Student(Base):
    __tablename__ = "students"

    student_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )

    usn: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False
    )

    admission_year: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    def semester_for(self, reference_date: date) -> int | None:
        """
        Calculate the student's semester for a given date.

        August–January: odd semester
        February–July: even semester
        """

        if reference_date.month >= 8:
            academic_year_start = reference_date.year
            semester_in_year = 1
        else:
            academic_year_start = reference_date.year - 1
            semester_in_year = (
                1 if reference_date.month == 1 else 2
            )

        if academic_year_start < self.admission_year:
            return None

        semester = (
            (academic_year_start - self.admission_year) * 2
            + semester_in_year
        )

        return semester if 1 <= semester <= 8 else None

    @property
    def current_semester(self) -> int | None:
        """Return the semester based on the current campus-local date."""

        campus_now = datetime.now(
            ZoneInfo("Asia/Kolkata")
        )

        return self.semester_for(campus_now.date())

    user: Mapped["User"] = relationship(
        back_populates="student_profile"
    )

    enrollments: Mapped[list["Enrollment"]] = relationship(
    back_populates="student"
)
