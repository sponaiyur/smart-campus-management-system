
from sqlalchemy import ForeignKey, String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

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

    user: Mapped["User"] = relationship(
        back_populates="student_profile"
    )

    enrollments: Mapped[list["Enrollment"]] = relationship(
    back_populates="student"
)
