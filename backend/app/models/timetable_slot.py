
from sqlalchemy import (
    Integer,
    String,
    SmallInteger,
    Time,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class TimetableSlot(Base):
    __tablename__ = "timetable_slots"

    __table_args__ = (
        UniqueConstraint(
            "offering_id",
            "day_of_week",
            "start_time",
            name="uq_timetable_slot"
        ),
        CheckConstraint(
            "day_of_week BETWEEN 0 AND 6",
            name="ck_timetable_day"
        ),
        CheckConstraint(
            "start_time < end_time",
            name="ck_timetable_time_range"
        ),
        Index(
            "ix_timetable_day_time",
            "day_of_week",
            "start_time"
        ),
    )

    slot_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    offering_id: Mapped[int] = mapped_column(
        ForeignKey("course_offerings.offering_id", ondelete="CASCADE"),
        nullable=False
    )

    campus_location_id: Mapped[int] = mapped_column(
        ForeignKey(
            "campus_locations.campus_location_id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    # Monday = 0, Tuesday = 1, ... Sunday = 6
    day_of_week: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False
    )

    start_time: Mapped[Time] = mapped_column(
        Time,
        nullable=False
    )

    end_time: Mapped[Time] = mapped_column(
        Time,
        nullable=False
    )

    offering: Mapped["CourseOffering"] = relationship(
        back_populates="timetable_slots"
    )

    campus_location: Mapped["CampusLocation"] = relationship(
        back_populates="timetable_slots"
    )

    session_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="LECTURE"
    )
