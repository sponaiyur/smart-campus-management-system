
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

SUPPORTED_SEMESTERS = {3, 5}


class TimetableUnavailableError(Exception):
    """Raised when the student is not eligible for an available timetable."""


def get_campus_now() -> datetime:
    """Return the current datetime in the campus timezone."""
    return datetime.now(CAMPUS_TIMEZONE)


def get_student_timetable(
    db: Session,
    student_id: int,
    day_of_week: int,
    semester: int,
) -> list[dict]:
    """Retrieve a student's enrolled timetable for one weekday."""

    statement = (
        select(TimetableSlot, Course, CampusLocation)
        .join(
            CourseOffering,
            TimetableSlot.offering_id == CourseOffering.offering_id,
        )
        .join(
            Course,
            CourseOffering.course_id == Course.course_id,
        )
        .outerjoin(
            CampusLocation,
            TimetableSlot.campus_location_id
            == CampusLocation.campus_location_id,
        )
        .join(
            Enrollment,
            Enrollment.offering_id == CourseOffering.offering_id,
        )
        .where(
            Enrollment.student_id == student_id,
            Enrollment.enrollment_status == "ACTIVE",
            TimetableSlot.day_of_week == day_of_week,
            CourseOffering.semester == semester,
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
            "campus_location_id": slot.campus_location_id,
            "building": (
                location.name if location else "Unavailable location"
            ),
            "location_is_active": (
                location.is_active if location else False
            ),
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
        key=lambda slot: slot["start_time"],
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
            slot
            for slot in ordered
            if slot["end_time"] <= current_time
        ]

        upcoming_classes = [
            slot
            for slot in ordered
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

    The student's semester is calculated dynamically from
    their admission year and the supplied/current campus date.

    If current_datetime is omitted, campus-local live time is used.
    """

    now = current_datetime or get_campus_now()

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError(
            "Simulated datetime must include a timezone offset."
        )

    now = now.astimezone(CAMPUS_TIMEZONE)

    # 1. Retrieve the authenticated student's profile.
    student = db.scalar(
        select(Student).where(Student.user_id == user_id)
    )

    if student is None:
        raise ValueError(
            "No student profile is associated with this account."
        )

    # 2. Determine the student's current semester dynamically.
    student_semester = student.semester_for(now.date())

    # 3. Only semesters with seeded timetable data are supported.
    if student_semester not in SUPPORTED_SEMESTERS:
        semester_description = (
            str(student_semester)
            if student_semester is not None
            else "unavailable"
        )

        raise TimetableUnavailableError(
            "The Timetable Navigator currently supports "
            "Semesters 3 and 5 only. "
            f"Your calculated semester is {semester_description}."
        )

    # 4. Retrieve the timetable using the calculated semester.
    # Active enrollment is still required.
    timetable = get_student_timetable(
        db=db,
        student_id=student.student_id,
        day_of_week=now.weekday(),
        semester=student_semester,
    )

    # 5. Resolve current and upcoming classes.
    resolution = resolve_schedule(timetable, now)

    source = resolution["current_class"]
    destination = resolution["next_class"]

    route = None
    navigation_message = None

    # 6. Resolve navigation independently of timetable status.
    if source is None:
        navigation_status = "NO_SOURCE"
        navigation_message = (
            "A starting building cannot be inferred from the timetable."
        )

    elif destination is None:
        navigation_status = "NO_DESTINATION"
        navigation_message = (
            "There are no upcoming classes requiring navigation today."
        )

    elif (
        not source["location_is_active"]
        or not destination["location_is_active"]
    ):
        navigation_status = "LOCATION_UNAVAILABLE"
        navigation_message = (
            "Navigation is unavailable because one or both "
            "class buildings are inactive or unavailable."
        )

    elif (
        source["campus_location_id"]
        == destination["campus_location_id"]
    ):
        navigation_status = "SAME_LOCATION"
        navigation_message = (
            "Your current and upcoming classes are in the same building."
        )

    else:
        try:
            route = calculate_route(
                db=db,
                start_location_id=source["campus_location_id"],
                destination_location_id=destination["campus_location_id"],
            )

            navigation_status = "ROUTE_AVAILABLE"

        except ValueError as exc:
            navigation_status = "ROUTE_UNAVAILABLE"
            navigation_message = str(exc)

    # 7. Return the existing response structure.
    return {
        "student_id": student.student_id,
        "student_semester": student_semester,
        "date": now.date(),
        "current_datetime": now.isoformat(),
        "day_of_week": now.weekday(),
        "timetable": timetable,
        **resolution,
        "navigation_status": navigation_status,
        "navigation_message": navigation_message,
        "route": route,
    }
