"""Tests for Student/Faculty CRUD, constraints, attendance, marks, and timetable conflicts."""

from __future__ import annotations

from datetime import date, time

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    Assessment,
    Attendance,
    Classroom,
    CourseOffering,
    Department,
    Enrollment,
    Faculty,
    Marks,
    Program,
    Student,
    Timetable,
)
from app.services.grading import compute_grade
from tests.conftest import login_as


def test_student_crud_flow(app, client):
    login_as(client, "admin")
    with app.app_context():
        dept_id = Department.query.first().id
        prog_id = Program.query.first().id

    resp = client.post(
        "/students/new",
        data={
            "roll_number": "24CSE1099",
            "first_name": "Riya",
            "last_name": "Kapoor",
            "email": "riya@test.edu",
            "phone": "9999999999",
            "department_id": dept_id,
            "program_id": prog_id,
            "current_semester": 5,
            "admission_year": 2024,
            "password": "ValidPass123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"24CSE1099" in resp.data

    with app.app_context():
        stu = Student.query.filter_by(roll_number="24CSE1099").first()
        assert stu is not None
        stu_id = stu.id

    edit_resp = client.post(
        f"/students/{stu_id}/edit",
        data={
            "first_name": "Riya",
            "last_name": "Malhotra",
            "email": "riya@test.edu",
            "phone": "8888888888",
            "department_id": dept_id,
            "program_id": prog_id,
            "current_semester": 6,
            "admission_year": 2024,
            "status": "active",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Malhotra" in edit_resp.data

    deact = client.post(f"/students/{stu_id}/deactivate", follow_redirects=True)
    assert deact.status_code == 200
    with app.app_context():
        assert db.session.get(Student, stu_id).status == "inactive"


def test_faculty_crud_flow(app, client):
    login_as(client, "admin")
    with app.app_context():
        dept_id = Department.query.first().id

    resp = client.post(
        "/faculty/new",
        data={
            "employee_code": "FAC999",
            "first_name": "Vikram",
            "last_name": "Mehta",
            "email": "vikram@test.edu",
            "designation": "Associate Professor",
            "department_id": dept_id,
            "password": "ValidPass123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"FAC999" in resp.data
    with app.app_context():
        assert Faculty.query.filter_by(employee_code="FAC999").first() is not None


def test_duplicate_enrollment_blocked(app):
    with app.app_context():
        stu = Student.query.first()
        off = CourseOffering.query.first()
        dup = Enrollment(student_id=stu.id, offering_id=off.id, status="enrolled")
        db.session.add(dup)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_attendance_duplicate_and_marking(app, client):
    login_as(client, "fac1")
    with app.app_context():
        off = CourseOffering.query.first()
        enr = Enrollment.query.filter_by(offering_id=off.id).first()

    # Mark attendance via UI
    resp = client.post(
        "/attendance/mark",
        data={
            "offering_id": off.id,
            "attendance_date": "2026-08-10",
            f"status_{enr.id}": "absent",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Shortage" in resp.data

    # DB unique constraint prevents duplicate (enrollment_id, attendance_date)
    with app.app_context():
        dup = Attendance(enrollment_id=enr.id, attendance_date=date(2026, 8, 10), status="present")
        db.session.add(dup)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_marks_validation_and_grading(app, client):
    assert compute_grade(46, 50, 20) == "O"
    assert compute_grade(18, 50, 20) == "F"
    with pytest.raises(ValueError):
        compute_grade(55, 50, 20)

    login_as(client, "fac1")
    with app.app_context():
        assess = Assessment.query.first()
        stu = Student.query.first()

    # Invalid marks > max_marks should be rejected
    bad = client.post(
        f"/examinations/assessments/{assess.id}/marks",
        data={f"marks_{stu.id}": "75"},
        follow_redirects=True,
    )
    assert bad.status_code == 200
    assert b"Marks validation error" in bad.data
    with app.app_context():
        assert Marks.query.count() == 0

    # Valid marks should save and compute grade
    good = client.post(
        f"/examinations/assessments/{assess.id}/marks",
        data={f"marks_{stu.id}": "42.5"},
        follow_redirects=True,
    )
    assert good.status_code == 200
    with app.app_context():
        m = Marks.query.first()
        assert m is not None
        assert m.marks_obtained == 42.5
        assert m.grade == "A+"


def test_timetable_conflict_detection(app, client):
    login_as(client, "admin")
    with app.app_context():
        offs = CourseOffering.query.all()
        rooms = Classroom.query.all()
        off1_id, off2_id = offs[0].id, offs[1].id
        room1_id, room2_id = rooms[0].id, rooms[1].id

    # Schedule off1 in room1 on Monday 09:00-10:00
    r1 = client.post(
        "/timetable/create",
        data={
            "offering_id": off1_id,
            "classroom_id": room1_id,
            "day_of_week": 1,
            "start_time": "09:00",
            "end_time": "10:00",
        },
        follow_redirects=True,
    )
    assert r1.status_code == 200
    assert b"Timetable slot scheduled" in r1.data

    # Overlapping classroom + faculty conflict (same faculty teaches off2, room1 at 09:30-10:30)
    r2 = client.post(
        "/timetable/create",
        data={
            "offering_id": off2_id,
            "classroom_id": room2_id,
            "day_of_week": 1,
            "start_time": "09:30",
            "end_time": "10:30",
        },
        follow_redirects=True,
    )
    assert r2.status_code == 200
    assert b"Schedule Conflict" in r2.data
    with app.app_context():
        assert Timetable.query.count() == 1
