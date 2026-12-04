
from datetime import datetime, time
from zoneinfo import ZoneInfo

import pytest
from app.models import (
    User,
    Student,
    Course,
    CourseOffering,
    Enrollment,
    TimetableSlot,
    CampusLocation,
)
from app.services.timetable import resolve_schedule, get_student_timetable


IST = ZoneInfo("Asia/Kolkata")


def make_slot(
    name,
    start,
    end,
    location_id,
):
    return {
        "slot_id": location_id,
        "course_name": name,
        "course_code": name.upper().replace(" ", "-"),
        "session_type": "LECTURE",
        "display_name": name,
        "start_time": time.fromisoformat(start),
        "end_time": time.fromisoformat(end),
        "campus_location_id": location_id,
        "building": f"Building {location_id}",
    }


MONDAY_SCHEDULE = [
    make_slot("DBMS", "09:00", "10:00", 1),
    make_slot("MLOps", "10:00", "11:00", 2),
    make_slot("ANN and DL", "11:30", "12:30", 3),
    make_slot("POME", "12:30", "13:30", 4),
]


def simulate(hour, minute):
    return datetime(
        2026, 12, 7,
        hour, minute,
        tzinfo=IST
    )


def test_during_class():
    result = resolve_schedule(
        MONDAY_SCHEDULE,
        simulate(10, 30)
    )

    assert result["resolution_status"] == "IN_CLASS"
    assert result["current_class"]["course_name"] == "MLOps"
    assert result["next_class"]["course_name"] == "ANN and DL"


def test_during_break():
    result = resolve_schedule(
        MONDAY_SCHEDULE,
        simulate(11, 15)
    )

    assert result["resolution_status"] == "BETWEEN_CLASSES"
    assert result["current_class"]["course_name"] == "MLOps"
    assert result["next_class"]["course_name"] == "ANN and DL"


def test_exact_class_start():
    result = resolve_schedule(
        MONDAY_SCHEDULE,
        simulate(11, 30)
    )

    assert result["resolution_status"] == "IN_CLASS"
    assert result["current_class"]["course_name"] == "ANN and DL"
    assert result["next_class"]["course_name"] == "POME"


def test_exact_class_end():
    result = resolve_schedule(
        MONDAY_SCHEDULE,
        simulate(11, 0)
    )

    assert result["resolution_status"] == "BETWEEN_CLASSES"
    assert result["current_class"]["course_name"] == "MLOps"
    assert result["next_class"]["course_name"] == "ANN and DL"


def test_before_first_class():
    result = resolve_schedule(
        MONDAY_SCHEDULE,
        simulate(8, 30)
    )

    assert result["resolution_status"] == "BEFORE_FIRST_CLASS"
    assert result["current_class"] is None
    assert result["next_class"]["course_name"] == "DBMS"


def test_after_last_class():
    result = resolve_schedule(
        MONDAY_SCHEDULE,
        simulate(14, 0)
    )

    assert result["resolution_status"] == "NO_UPCOMING_CLASS"
    assert result["current_class"]["course_name"] == "POME"
    assert result["next_class"] is None


def test_empty_timetable():
    result = resolve_schedule(
        [],
        simulate(10, 0)
    )

    assert result["resolution_status"] == "NO_SOURCE"
    assert result["current_class"] is None
    assert result["next_class"] is None


def test_same_building_classes_are_preserved():
    schedule = [
        make_slot("DBMS Lab", "14:30", "15:30", 5),
        make_slot("DBMS Lab", "15:30", "16:30", 5),
    ]

    result = resolve_schedule(
        schedule,
        simulate(14, 45)
    )

    assert result["resolution_status"] == "IN_CLASS"
    assert result["current_class"]["course_name"] == "DBMS Lab"
    assert result["next_class"]["course_name"] == "DBMS Lab"
    assert (
        result["current_class"]["campus_location_id"]
        == result["next_class"]["campus_location_id"]
    )


def test_timezone_naive_datetime_rejected():
    with pytest.raises(ValueError):
        resolve_schedule(
            MONDAY_SCHEDULE,
            datetime(2026, 12, 7, 10, 30)
        )

def test_timetable_includes_classes_with_inactive_locations(db_session):
    user = User(
        email="inactive-location@example.test",
        full_name="Test Student",
        password_hash="not-used",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    student = Student(
        user_id=user.user_id,
        usn="TEST001",
        admission_year=2024,
    )

    course = Course(
        course_code="TEST-DBMS",
        course_name="Database Management Systems",
    )

    inactive_location = CampusLocation(
        name="Inactive Building",
        location_type="BUILDING",
        is_active=False,
    )

    db_session.add_all([student, course, inactive_location])
    db_session.flush()

    offering = CourseOffering(
        course_id=course.course_id,
        academic_year="2026-2027",
        semester=5,
        section="TEST",
    )
    db_session.add(offering)
    db_session.flush()

    enrollment = Enrollment(
        student_id=student.student_id,
        offering_id=offering.offering_id,
        enrollment_status="ACTIVE",
    )

    slot = TimetableSlot(
        offering_id=offering.offering_id,
        campus_location_id=inactive_location.campus_location_id,
        day_of_week=0,
        start_time=time(10, 0),
        end_time=time(11, 0),
        session_type="LECTURE",
    )

    db_session.add_all([enrollment, slot])
    db_session.commit()

    timetable = get_student_timetable(
        db=db_session,
        student_id=student.student_id,
        day_of_week=0,
        semester=5,
    )

    assert len(timetable) == 1
    assert timetable[0]["course_name"] == "Database Management Systems"
    assert timetable[0]["building"] == "Inactive Building"
    assert timetable[0]["location_is_active"] is False
