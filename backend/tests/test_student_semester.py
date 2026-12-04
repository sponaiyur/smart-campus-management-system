from datetime import date

from app.models.student import Student


def make_student(admission_year=2024):
    return Student(
        usn="TEST001",
        admission_year=admission_year,
        user_id=1,
    )


def test_semester_five_in_december_2026():
    student = make_student()

    assert student.semester_for(date(2026, 12, 4)) == 5


def test_semester_five_in_january_2027():
    student = make_student()

    assert student.semester_for(date(2027, 1, 31)) == 5


def test_semester_six_starts_in_february():
    student = make_student()

    assert student.semester_for(date(2027, 2, 1)) == 6


def test_next_odd_semester_starts_in_august():
    student = make_student()

    assert student.semester_for(date(2027, 8, 1)) == 7


def test_semester_two():
    student = make_student()

    assert student.semester_for(date(2025, 3, 15)) == 2


def test_before_admission_period():
    student = make_student()

    assert student.semester_for(date(2024, 7, 31)) is None


def test_after_eighth_semester():
    student = make_student()

    assert student.semester_for(date(2028, 8, 1)) is None