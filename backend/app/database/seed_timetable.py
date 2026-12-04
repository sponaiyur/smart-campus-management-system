
# NOTE:
# The locations assigned below are representative demo mappings.
# They are NOT dependent on real-life classroom or building locations.
# They are used solely to demonstrate route generation and map-path changes.

from datetime import time

from sqlalchemy import select, delete

from app.database.session import SessionLocal
from app.models import (
    Student,
    Course,
    CourseOffering,
    Enrollment,
    TimetableSlot,
    CampusLocation,
)


DEMO_USN = "DEMO001"

ACADEMIC_YEAR = "2026-2027"
SEMESTER = 5
SECTION = "DEMO"


# Course definitions: course_code -> course_name
COURSES = {
    "POME": "Principles of Management and Economics",
    "MLOPS": "MLOps",
    "ANN-DL": "Artificial Neural Networks and Deep Learning",
    "DBMS": "Database Management Systems",
    "EDGE-AI": "Edge AI",
    "COUNSELLING": "Counselling",
}


# Each entry:
# (day, start_time, end_time, course_code, building, session_type)
#
# Monday = 0, Tuesday = 1, Wednesday = 2,
# Thursday = 3, Friday = 4

TIMETABLE = [
    # MONDAY
    (0, time(10, 0), time(11, 0), "MLOPS", "AIML/MCA", "LECTURE"),
    (0, time(11, 30), time(12, 30), "ANN-DL", "CSE", "LECTURE"),
    (0, time(12, 30), time(13, 30), "COUNSELLING", "EEE", "ACTIVITY"),

    # TUESDAY
    (1, time(9, 0), time(10, 0), "POME", "IEM", "LECTURE"),
    (1, time(10, 0), time(11, 0), "ANN-DL", "CSE", "LECTURE"),
    (1, time(11, 30), time(12, 30), "MLOPS", "AIML/MCA", "LECTURE"),
    (1, time(12, 30), time(13, 30), "DBMS", "CSE", "LECTURE"),

    # WEDNESDAY
    (2, time(9, 0), time(10, 0), "ANN-DL", "Admin block", "LAB"),
    (2, time(10, 0), time(11, 0), "MLOPS", "AIML/MCA", "LECTURE"),
    (2, time(11, 30), time(12, 30), "DBMS", "CSE", "LECTURE"),
    (2, time(12, 30), time(13, 30), "POME", "IEM", "LECTURE"),
    (2, time(14, 30), time(15, 30), "DBMS", "Admin block", "LAB"),
    (2, time(15, 30), time(16, 30), "DBMS", "Admin block", "LAB"),

    # THURSDAY
    (3, time(9, 0), time(10, 0), "DBMS", "CSE", "LECTURE"),
    (3, time(10, 0), time(11, 0), "POME", "IEM", "LECTURE"),
    (3, time(12, 30), time(13, 30), "EDGE-AI", "ECE", "LECTURE"),
    (3, time(14, 30), time(15, 30), "EDGE-AI", "ECE", "LECTURE"),
    (3, time(15, 30), time(16, 30), "EDGE-AI", "ECE", "LECTURE"),

    # FRIDAY
    (4, time(9, 0), time(10, 0), "ANN-DL", "Admin block", "LAB"),
    (4, time(10, 0), time(11, 0), "ANN-DL", "Admin block", "LAB"),
    (4, time(11, 30), time(12, 30), "MLOPS", "AIML/MCA", "LECTURE"),
]


def validate_timetable():
    """Validate the static timetable before touching the database."""

    slots_by_day = {}

    for day, start, end, course_code, location, session_type in TIMETABLE:

        if day not in range(5):
            raise ValueError(f"Invalid weekday: {day}")

        if start >= end:
            raise ValueError(
                f"Invalid time range: {course_code}, {start}-{end}"
            )

        if course_code not in COURSES:
            raise ValueError(
                f"Undefined course code: {course_code}"
            )

        if session_type not in {"LECTURE", "LAB", "ACTIVITY"}:
            raise ValueError(
                f"Invalid session type: {session_type}"
            )

        slots_by_day.setdefault(day, []).append(
            (start, end, course_code)
        )

    for day, slots in slots_by_day.items():
        slots.sort(key=lambda item: item[0])

        for previous, current in zip(slots, slots[1:]):
            if current[0] < previous[1]:
                raise ValueError(
                    f"Overlapping timetable slots on day {day}: "
                    f"{previous[2]} and {current[2]}"
                )


def seed_timetable():
    validate_timetable()

    db = SessionLocal()

    try:
        # 1. Resolve the demo student.
        student = db.scalar(
            select(Student).where(Student.usn == DEMO_USN)
        )

        if student is None:
            raise ValueError(
                f"Demo student with USN {DEMO_USN} not found. "
                "Run the user seeder first."
            )

        # 2. Resolve all required campus locations.
        required_locations = {
            entry[4] for entry in TIMETABLE
        }

        locations = db.scalars(
            select(CampusLocation).where(
                CampusLocation.name.in_(required_locations),
                CampusLocation.is_active.is_(True)
            )
        ).all()

        location_map = {
            location.name: location
            for location in locations
        }

        missing_locations = required_locations - location_map.keys()

        if missing_locations:
            raise ValueError(
                "The following campus locations are missing or inactive: "
                f"{sorted(missing_locations)}. "
                "Run the navigation seeder first."
            )

        # 3. Create or reuse courses.
        course_map = {}

        for course_code, course_name in COURSES.items():
            course = db.scalar(
                select(Course).where(
                    Course.course_code == course_code
                )
            )

            if course is None:
                course = Course(
                    course_code=course_code,
                    course_name=course_name
                )
                db.add(course)
                db.flush()
            else:
                course.course_name = course_name

            course_map[course_code] = course

        # 4. Create or reuse course offerings.
        offering_map = {}

        for course_code, course in course_map.items():
            offering = db.scalar(
                select(CourseOffering).where(
                    CourseOffering.course_id == course.course_id,
                    CourseOffering.academic_year == ACADEMIC_YEAR,
                    CourseOffering.semester == SEMESTER,
                    CourseOffering.section == SECTION
                )
            )

            if offering is None:
                offering = CourseOffering(
                    course_id=course.course_id,
                    academic_year=ACADEMIC_YEAR,
                    semester=SEMESTER,
                    section=SECTION
                )
                db.add(offering)
                db.flush()

            offering_map[course_code] = offering

        # 5. Ensure the demo student is enrolled in every offering.
        for offering in offering_map.values():
            enrollment = db.scalar(
                select(Enrollment).where(
                    Enrollment.student_id == student.student_id,
                    Enrollment.offering_id == offering.offering_id
                )
            )

            if enrollment is None:
                db.add(
                    Enrollment(
                        student_id=student.student_id,
                        offering_id=offering.offering_id,
                        enrollment_status="ACTIVE"
                    )
                )
            else:
                enrollment.enrollment_status = "ACTIVE"

        db.flush()

        # 6. Synchronize timetable slots.
        # Existing slots in this dedicated DEMO section are managed
        # by this seeder, so obsolete entries are removed.

        offering_ids = [
            offering.offering_id
            for offering in offering_map.values()
        ]

        existing_slots = db.scalars(
            select(TimetableSlot).where(
                TimetableSlot.offering_id.in_(offering_ids)
            )
        ).all()

        existing_map = {
            (
                slot.offering_id,
                slot.day_of_week,
                slot.start_time
            ): slot
            for slot in existing_slots
        }

        desired_keys = set()
        inserted = 0
        updated = 0

        for day, start, end, course_code, location_name, session_type in TIMETABLE:

            offering = offering_map[course_code]
            location = location_map[location_name]

            key = (
                offering.offering_id,
                day,
                start
            )

            desired_keys.add(key)

            slot = existing_map.get(key)

            if slot is None:
                db.add(
                    TimetableSlot(
                        offering_id=offering.offering_id,
                        campus_location_id=location.campus_location_id,
                        day_of_week=day,
                        start_time=start,
                        end_time=end,
                        session_type=session_type
                    )
                )
                inserted += 1

            else:
                slot.campus_location_id = location.campus_location_id
                slot.end_time = end
                slot.session_type = session_type
                updated += 1

        # Remove slots that no longer exist in the source timetable.
        stale_slots = [
            slot
            for key, slot in existing_map.items()
            if key not in desired_keys
        ]

        for slot in stale_slots:
            db.delete(slot)

        db.commit()

        print("\nDemo timetable seeded successfully.")
        print(f"Student: {student.usn}")
        print(f"Courses: {len(course_map)}")
        print(f"Course offerings: {len(offering_map)}")
        print(f"Timetable slots inserted: {inserted}")
        print(f"Timetable slots updated: {updated}")
        print(f"Obsolete slots removed: {len(stale_slots)}")
        print(f"Total timetable slots: {len(TIMETABLE)}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_timetable()
