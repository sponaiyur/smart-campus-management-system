
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Student,
    Enrollment,
    CourseOffering,
    Course,
    TimetableSlot,
    CampusLocation,
)

from app.services.navigation import calculate_route


CAMPUS_TIMEZONE = ZoneInfo("Asia/Kolkata")


def get_campus_now() -> datetime:
    """Return the current datetime in the campus timezone."""
    return datetime.now(CAMPUS_TIMEZONE)


def get_student_timetable(
    db: Session,
    student_id: int,
    day_of_week: int,
) -> list[dict]:
    """Retrieve a student's timetable for one weekday."""

    statement = (
        select(TimetableSlot, Course, CampusLocation)
        .join(
            CourseOffering,
            TimetableSlot.offering_id == CourseOffering.offering_id
        )
        .join(
            Course,
            CourseOffering.course_id == Course.course_id
        )
        .join(
            CampusLocation,
            TimetableSlot.campus_location_id
            == CampusLocation.campus_location_id
        )
        .join(
            Enrollment,
            Enrollment.offering_id == CourseOffering.offering_id
        )
        .where(
            Enrollment.student_id == student_id,
            Enrollment.enrollment_status == "ACTIVE",
            TimetableSlot.day_of_week == day_of_week,
            CampusLocation.is_active.is_(True),
        )
        .order_by(TimetableSlot.start_time)
    )

    rows = db.execute(statement).all()

    return [
        {
            "slot_id": slot.slot_id,
            "course_name": course.course_name,
            "course_code": course.course_code,
            "session_type": slot.session_type,
            "display_name": (
                f"{course.course_name} (L)"
                if slot.session_type == "LAB"
                else course.course_name
            ),
            "start_time": slot.start_time,
            "end_time": slot.end_time,
            "campus_location_id": location.campus_location_id,
            "building": location.name,
        }
        for slot, course, location in rows
    ]


def resolve_schedule(
    timetable: list[dict],
    current_datetime: datetime,
) -> dict:
    """
    Resolve the current and next classes.

    Intervals are half-open:
        start_time <= current_time < end_time

    Between classes, the previous class is treated as
    the inferred source.
    """

    if (
        current_datetime.tzinfo is None
        or current_datetime.utcoffset() is None
    ):
        raise ValueError(
            "current_datetime must be timezone-aware."
        )

    current_time = current_datetime.astimezone(
        CAMPUS_TIMEZONE
    ).time().replace(tzinfo=None)

    ordered = sorted(
        timetable,
        key=lambda slot: slot["start_time"]
    )

    current_index = next(
        (
            index
            for index, slot in enumerate(ordered)
            if slot["start_time"] <= current_time < slot["end_time"]
        ),
        None,
    )

    source = None
    destination = None

    if current_index is not None:
        # A class is currently in progress.
        source = ordered[current_index]

        if current_index + 1 < len(ordered):
            destination = ordered[current_index + 1]
            resolution_status = "IN_CLASS"
        else:
            resolution_status = "NO_UPCOMING_CLASS"

    else:
        # No class is currently in progress.
        previous_classes = [
            slot for slot in ordered
            if slot["end_time"] <= current_time
        ]

        upcoming_classes = [
            slot for slot in ordered
            if slot["start_time"] > current_time
        ]

        if previous_classes:
            source = previous_classes[-1]

        if upcoming_classes:
            destination = upcoming_classes[0]

        if source and destination:
            resolution_status = "BETWEEN_CLASSES"
        elif source:
            resolution_status = "NO_UPCOMING_CLASS"
        elif destination:
            resolution_status = "BEFORE_FIRST_CLASS"
        else:
            resolution_status = "NO_SOURCE"

    return {
        "resolution_status": resolution_status,
        "current_class": source,
        "next_class": destination,
    }


def resolve_student_timetable(
    db: Session,
    user_id: int,
    current_datetime: datetime | None = None,
) -> dict:
    """
    Resolve today's timetable for the authenticated student.

    If current_datetime is omitted, campus-local live time is used.
    """

    now = current_datetime or get_campus_now()

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError(
            "Simulated datetime must include a timezone offset."
        )

    now = now.astimezone(CAMPUS_TIMEZONE)

    student = db.scalar(
        select(Student).where(Student.user_id == user_id)
    )

    if student is None:
        raise ValueError(
            "No student profile is associated with this account."
        )

    timetable = get_student_timetable(
        db=db,
        student_id=student.student_id,
        day_of_week=now.weekday(),
    )

    resolution = resolve_schedule(timetable, now)

    source = resolution["current_class"]
    destination = resolution["next_class"]

    route = None

    if source and destination:
        if (
            source["campus_location_id"]
            == destination["campus_location_id"]
        ):
            resolution["resolution_status"] = "SAME_LOCATION"
        else:
            route = calculate_route(
                db=db,
                start_location_id=source["campus_location_id"],
                destination_location_id=destination["campus_location_id"],
            )

    return {
        "student_id": student.student_id,
        "date": now.date(),
        "current_datetime": now.isoformat(),
        "day_of_week": now.weekday(),
        "timetable": timetable,
        **resolution,
        "route": route,
    }
