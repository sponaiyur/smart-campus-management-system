
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Staff(Base):
    __tablename__ = "staff"

    staff_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )

    employee_no: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False
    )

    designation: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="staff_profile"
    )

    course_offerings: Mapped[list["CourseOffering"]] = relationship(
    back_populates="instructor"
)
