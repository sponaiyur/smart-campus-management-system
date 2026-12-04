
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Course(Base):
    __tablename__ = "courses"

    course_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    course_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False
    )

    course_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    offerings: Mapped[list["CourseOffering"]] = relationship(
        back_populates="course"
    )
    