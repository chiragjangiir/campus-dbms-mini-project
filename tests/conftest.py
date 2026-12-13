"""Pytest fixtures for isolated in-memory SQLite testing."""

from __future__ import annotations

import sys
from datetime import date, time
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import (  # noqa: E402
    Assessment,
    Classroom,
    Course,
    CourseOffering,
    Department,
    Enrollment,
    Examination,
    Faculty,
    Program,
    Role,
    Semester,
    Student,
    User,
)
from app.services.db_views import sync_database_views  # noqa: E402


@pytest.fixture()
def app():
    """Create a fresh Flask app backed by an isolated in-memory SQLite database."""
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        _seed_minimal_test_data()
        sync_database_views()
        yield test_app
        db.session.remove()
        db.drop_all()


def _seed_minimal_test_data() -> None:
    r_admin = Role(name="admin", description="Admin")
    r_faculty = Role(name="faculty", description="Faculty")
    r_student = Role(name="student", description="Student")
    db.session.add_all([r_admin, r_faculty, r_student])
    db.session.flush()

    u_admin = User(username="admin", email="admin@test.edu", role_id=r_admin.id, is_active=True)
    u_admin.set_password("TestPass123")
    u_fac = User(username="fac1", email="fac1@test.edu", role_id=r_faculty.id, is_active=True)
    u_fac.set_password("TestPass123")
    u_stu = User(username="stu1", email="stu1@test.edu", role_id=r_student.id, is_active=True)
    u_stu.set_password("TestPass123")
    db.session.add_all([u_admin, u_fac, u_stu])
    db.session.flush()

    dept = Department(code="CSE", name="Computer Science", building="Block A")
    db.session.add(dept)
    db.session.flush()

    prog = Program(code="BTECH-CSE", name="B.Tech CSE", department_id=dept.id, duration_years=4, total_credits=160)
    sem = Semester(
        code="2026-ODD",
        name="Odd 2026",
        academic_year="2026-27",
        term_number=5,
        start_date=date(2026, 7, 15),
        end_date=date(2026, 12, 20),
        is_current=True,
    )
    room1 = Classroom(room_code="AB1-101", building="Block A", capacity=60, room_type="lecture")
    room2 = Classroom(room_code="AB1-102", building="Block A", capacity=60, room_type="lecture")
    db.session.add_all([prog, sem, room1, room2])
    db.session.flush()

    fac = Faculty(
        user_id=u_fac.id,
        employee_code="FAC001",
        first_name="Ananya",
        last_name="Rao",
        email="fac1@test.edu",
        designation="Professor",
        department_id=dept.id,
        is_active=True,
    )
    stu = Student(
        user_id=u_stu.id,
        roll_number="24CSE1001",
        first_name="Aarav",
        last_name="Sharma",
        email="stu1@test.edu",
        department_id=dept.id,
        program_id=prog.id,
        current_semester=5,
        admission_year=2024,
        status="active",
    )
    db.session.add_all([fac, stu])
    db.session.flush()

    c1 = Course(code="CS301", title="DBMS", department_id=dept.id, credits=4, semester_level=5, course_type="core")
    c2 = Course(code="CS302", title="OS", department_id=dept.id, credits=4, semester_level=5, course_type="core")
    db.session.add_all([c1, c2])
    db.session.flush()

    off1 = CourseOffering(course_id=c1.id, semester_id=sem.id, faculty_id=fac.id, section="A", max_capacity=60)
    off2 = CourseOffering(course_id=c2.id, semester_id=sem.id, faculty_id=fac.id, section="A", max_capacity=60)
    db.session.add_all([off1, off2])
    db.session.flush()

    enr1 = Enrollment(student_id=stu.id, offering_id=off1.id, status="enrolled")
    db.session.add(enr1)
    db.session.flush()

    exam = Examination(
        name="Mid-Term 2026",
        exam_type="mid_term",
        semester_id=sem.id,
        start_date=date(2026, 9, 20),
        end_date=date(2026, 9, 25),
        is_published=True,
    )
    db.session.add(exam)
    db.session.flush()

    assess = Assessment(
        examination_id=exam.id,
        offering_id=off1.id,
        title="Mid-Term Paper",
        max_marks=50.0,
        passing_marks=20.0,
        weightage_percent=30.0,
    )
    db.session.add(assess)
    db.session.commit()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_as(client, username: str, password: str = "TestPass123"):
    return client.post(
        "/auth/login",
        data={"identifier": username, "password": password},
        follow_redirects=True,
    )
