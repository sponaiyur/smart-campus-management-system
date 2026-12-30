
"""
Additive Semester 3 timetable seeder.

- Does not delete existing course offerings, enrollments, or timetable slots.
- Creates/reuses Semester 3 courses and offerings.
- Enrolls all students whose calculated current semester is 3.
- Creates or updates the Semester 3 timetable slots.
- Safe to run repeatedly.

Run from backend/:
    python -m app.database.seed_sem_3_candidates
"""

from datetime import time, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import (
    Student,
    Course,
    CourseOffering,
    Enrollment,
    TimetableSlot,
    CampusLocation,
)


CAMPUS_TIMEZONE = ZoneInfo("Asia/Kolkata")

ACADEMIC_YEAR = "2026-2027"
SEMESTER = 3
SECTION = "DEMO-S3"


# Course code -> full course name
COURSES = {
    "MA231ET": (
        "Mathematics for Artificial Intelligence "
        "and Machine Learning"
    ),
    "XX232TX": "Basket Courses - Group A",
    "AI233AI": "Fundamentals of Data Structures and Analysis",
    "AI234AI": "Foundations of Cyber Physical Systems",
    "AI235AT": "Statistics for Data Science",
    "AI237DL": "Design Thinking Lab",
}


# Course code -> exact CampusLocation.name
COURSE_LOCATIONS = {
    "MA231ET": "Admin block",
    "XX232TX": "Civil",
    "AI233AI": "CSE",
    "AI234AI": "AIML/MCA",
    "AI235AT": "IEM",
    "AI237DL": "DTH",
}


# Each entry:
# (day, start, end, course_code, session_type)
#
# Monday = 0, Tuesday = 1, Wednesday = 2,
# Thursday = 3, Friday = 4
#
# Tutorials are represented as LECTURE.
# Practical sessions are represented as LAB.

TIMETABLE = [
    # MONDAY
    (0, time(9, 0), time(10, 0), "MA231ET", "LECTURE"),
    (0, time(10, 0), time(11, 0), "XX232TX", "LECTURE"),
    (0, time(11, 30), time(12, 30), "AI234AI", "LECTURE"),
    (0, time(12, 30), time(13, 30), "AI235AT", "LECTURE"),

    # TUESDAY
    (1, time(9, 0), time(10, 0), "MA231ET", "LECTURE"),
    (1, time(10, 0), time(11, 0), "AI233AI", "LECTURE"),
    (1, time(11, 30), time(12, 30), "AI233AI", "LECTURE"),
    (1, time(12, 30), time(13, 30), "AI235AT", "LECTURE"),

    # WEDNESDAY
    (2, time(9, 0), time(10, 0), "MA231ET", "LECTURE"),
    (2, time(10, 0), time(11, 0), "XX232TX", "LECTURE"),
    (2, time(11, 30), time(12, 30), "AI234AI", "LECTURE"),
    (2, time(12, 30), time(13, 30), "AI235AT", "LECTURE"),

    # THURSDAY
    (3, time(9, 0), time(10, 0), "AI234AI", "LAB"),
    (3, time(10, 0), time(11, 0), "AI234AI", "LAB"),
    (3, time(11, 30), time(12, 30), "MA231ET", "LECTURE"),
    (3, time(14, 30), time(15, 30), "AI237DL", "LAB"),
    (3, time(15, 30), time(16, 30), "AI237DL", "LAB"),

    # FRIDAY
    (4, time(9, 0), time(10, 0), "XX232TX", "LECTURE"),
    (4, time(10, 0), time(11, 0), "AI233AI", "LAB"),
    (4, time(11, 30), time(12, 30), "AI233AI", "LAB"),
    (4, time(12, 30), time(13, 30), "AI235AT", "LECTURE"),
]


def validate_timetable():
    """Validate timetable definitions before database changes."""

    slots_by_day = {}

    for day, start, end, course_code, session_type in TIMETABLE:

        if day not in range(5):
            raise ValueError(f"Invalid weekday: {day}")

        if start >= end:
            raise ValueError(
                f"Invalid time range for {course_code}: "
                f"{start} - {end}"
            )

        if course_code not in COURSES:
            raise ValueError(
                f"Undefined course code: {course_code}"
            )

        if session_type not in {"LECTURE", "LAB"}:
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


def seed_sem_3_candidates():
    validate_timetable()

    db = SessionLocal()

    try:
        today = datetime.now(CAMPUS_TIMEZONE).date()

        # 1. Identify all students currently in Semester 3.
        students = db.scalars(
            select(Student)
        ).all()

        sem_3_students = [
            student
            for student in students
            if student.semester_for(today) == SEMESTER
        ]

        if not sem_3_students:
            raise ValueError(
                "No students currently qualify for Semester 3."
            )

        print(
            f"Found {len(sem_3_students)} Semester 3 student(s)."
        )

        # 2. Resolve and validate all required campus locations.
        required_locations = set(COURSE_LOCATIONS.values())

        locations = db.scalars(
            select(CampusLocation).where(
                CampusLocation.name.in_(required_locations),
                CampusLocation.is_active.is_(True),
            )
        ).all()

        location_map = {
            location.name: location
            for location in locations
        }

        missing_locations = (
            required_locations - location_map.keys()
        )

        if missing_locations:
            raise ValueError(
                "Missing or inactive CampusLocation records: "
                f"{sorted(missing_locations)}. "
                "Check the exact names before running this seeder."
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
                    course_name=course_name,
                )
                db.add(course)
                db.flush()
            else:
                course.course_name = course_name

            course_map[course_code] = course

        # 4. Create or reuse Semester 3 course offerings.
        offering_map = {}

        for course_code, course in course_map.items():

            offering = db.scalar(
                select(CourseOffering).where(
                    CourseOffering.course_id == course.course_id,
                    CourseOffering.academic_year == ACADEMIC_YEAR,
                    CourseOffering.semester == SEMESTER,
                    CourseOffering.section == SECTION,
                )
            )

            if offering is None:
                offering = CourseOffering(
                    course_id=course.course_id,
                    academic_year=ACADEMIC_YEAR,
                    semester=SEMESTER,
                    section=SECTION,
                )
                db.add(offering)
                db.flush()

            offering_map[course_code] = offering

        # 5. Enroll every eligible Semester 3 student.
        enrollments_added = 0

        for student in sem_3_students:
            for offering in offering_map.values():

                enrollment = db.scalar(
                    select(Enrollment).where(
                        Enrollment.student_id == student.student_id,
                        Enrollment.offering_id == offering.offering_id,
                    )
                )

                if enrollment is None:
                    db.add(
                        Enrollment(
                            student_id=student.student_id,
                            offering_id=offering.offering_id,
                            enrollment_status="ACTIVE",
                        )
                    )
                    enrollments_added += 1

                elif enrollment.enrollment_status != "ACTIVE":
                    enrollment.enrollment_status = "ACTIVE"

        db.flush()

        # 6. Create or update Semester 3 timetable slots.
        # No existing slots are deleted.
        slots_added = 0
        slots_updated = 0

        for day, start, end, course_code, session_type in TIMETABLE:

            offering = offering_map[course_code]
            location = location_map[
                COURSE_LOCATIONS[course_code]
            ]

            slot = db.scalar(
                select(TimetableSlot).where(
                    TimetableSlot.offering_id == offering.offering_id,
                    TimetableSlot.day_of_week == day,
                    TimetableSlot.start_time == start,
                )
            )

            if slot is None:
                slot = TimetableSlot(
                    offering_id=offering.offering_id,
                    campus_location_id=location.campus_location_id,
                    day_of_week=day,
                    start_time=start,
                    end_time=end,
                    session_type=session_type,
                )
                db.add(slot)
                slots_added += 1

            else:
                slot.campus_location_id = (
                    location.campus_location_id
                )
                slot.end_time = end
                slot.session_type = session_type
                slots_updated += 1

        db.commit()

        print("\nSemester 3 timetable seeded successfully.")
        print(f"Academic year: {ACADEMIC_YEAR}")
        print(f"Semester: {SEMESTER}")
        print(f"Section: {SECTION}")
        print(f"Courses: {len(course_map)}")
        print(f"Course offerings: {len(offering_map)}")
        print(f"Eligible students: {len(sem_3_students)}")
        print(f"New enrollments: {enrollments_added}")
        print(f"Timetable slots inserted: {slots_added}")
        print(f"Timetable slots updated: {slots_updated}")
        print("Existing records were not deleted.")

        print("\nEnrolled students:")
        for student in sem_3_students:
            print(f"  - {student.usn}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_sem_3_candidates()
