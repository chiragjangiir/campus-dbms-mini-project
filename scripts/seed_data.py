"""Seed synthetic demonstration data for CampusDB.

Usage:
    python scripts/seed_data.py --admin-password "<your-local-admin-password>"

If --admin-password and DEMO_ADMIN_PASSWORD are not set, the script prompts
interactively or generates a one-time local demo password printed to stdout.
Never commit real passwords or production credentials.
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
from datetime import date, time, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import (  # noqa: E402
    Assessment,
    Attendance,
    Classroom,
    Course,
    CourseOffering,
    Department,
    Enrollment,
    Examination,
    Faculty,
    Marks,
    Program,
    Role,
    Semester,
    Student,
    Timetable,
    User,
)
from app.services.audit import log_audit  # noqa: E402
from app.services.db_views import sync_database_views  # noqa: E402
from app.services.grading import compute_grade  # noqa: E402


def _resolve_password(cli_val: str | None, env_key: str, label: str) -> tuple[str, bool]:
    if cli_val:
        return cli_val, False
    env_val = os.getenv(env_key, "").strip()
    if env_val:
        return env_val, False
    generated = f"Campus#{secrets.token_hex(4)}"
    print(f"[seed] Generated local {label} password: {generated}")
    return generated, True


def seed_all(admin_password: str, demo_user_password: str) -> None:
    """Populate synthetic departments, faculty, students, courses, attendance, marks, and timetable."""
    app = create_app()
    with app.app_context():
        db.create_all()

        # 1. Roles
        roles = {}
        for r_name, r_desc in [
            ("admin", "System administrator"),
            ("faculty", "Teaching faculty"),
            ("student", "Enrolled student"),
        ]:
            role = Role.query.filter_by(name=r_name).first()
            if not role:
                role = Role(name=r_name, description=r_desc)
                db.session.add(role)
                db.session.flush()
            roles[r_name] = role

        # 2. Admin User
        admin_user = User.query.filter_by(username="admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                email="admin@campusdb.edu.in",
                role_id=roles["admin"].id,
                is_active=True,
            )
            admin_user.set_password(admin_password)
            db.session.add(admin_user)
            db.session.flush()

        # Check if already seeded
        if Department.query.count() > 0:
            db.session.commit()
            sync_database_views()
            print("Database already contains academic records. Skipping duplicate seed.")
            return

        # 3. Departments
        depts = {
            "CSE": Department(code="CSE", name="Computer Science & Engineering", building="Block A"),
            "ECE": Department(code="ECE", name="Electronics & Communication Engineering", building="Block B"),
            "ME": Department(code="ME", name="Mechanical Engineering", building="Block C"),
        }
        db.session.add_all(depts.values())
        db.session.flush()

        # 4. Programs
        progs = {
            "BTECH-CSE": Program(code="BTECH-CSE", name="B.Tech Computer Science", department_id=depts["CSE"].id, duration_years=4, total_credits=160),
            "BTECH-ECE": Program(code="BTECH-ECE", name="B.Tech Electronics & Comm.", department_id=depts["ECE"].id, duration_years=4, total_credits=160),
            "BTECH-ME": Program(code="BTECH-ME", name="B.Tech Mechanical", department_id=depts["ME"].id, duration_years=4, total_credits=160),
        }
        db.session.add_all(progs.values())
        db.session.flush()

        # 5. Semesters
        sem_curr = Semester(
            code="2026-ODD",
            name="Odd Semester 2026-27",
            academic_year="2026-27",
            term_number=5,
            start_date=date(2026, 7, 15),
            end_date=date(2026, 12, 20),
            is_current=True,
        )
        db.session.add(sem_curr)
        db.session.flush()

        # 6. Classrooms
        rooms = [
            Classroom(room_code="AB1-301", building="Block A", capacity=60, room_type="lecture"),
            Classroom(room_code="AB1-302", building="Block A", capacity=60, room_type="lecture"),
            Classroom(room_code="LAB-CS1", building="Block A", capacity=40, room_type="lab"),
            Classroom(room_code="AB2-201", building="Block B", capacity=60, room_type="lecture"),
        ]
        db.session.add_all(rooms)
        db.session.flush()

        # 7. Faculty (synthetic)
        faculty_specs = [
            ("FAC101", "Dr. Ananya", "Rao", "ananya.rao@campusdb.edu.in", "Professor", depts["CSE"].id),
            ("FAC102", "Prof. Vikram", "Mehta", "vikram.mehta@campusdb.edu.in", "Associate Professor", depts["CSE"].id),
            ("FAC201", "Dr. Siddharth", "Nair", "siddharth.nair@campusdb.edu.in", "Associate Professor", depts["ECE"].id),
            ("FAC301", "Prof. Kavita", "Deshmukh", "kavita.deshmukh@campusdb.edu.in", "Assistant Professor", depts["ME"].id),
        ]
        faculty_objs = []
        for emp, fn, ln, email, desig, d_id in faculty_specs:
            u = User(username=emp.lower(), email=email, role_id=roles["faculty"].id, is_active=True)
            u.set_password(demo_user_password)
            db.session.add(u)
            db.session.flush()
            f = Faculty(
                user_id=u.id,
                employee_code=emp,
                first_name=fn,
                last_name=ln,
                email=email,
                designation=desig,
                department_id=d_id,
                joining_date=date(2020, 8, 1),
                is_active=True,
            )
            db.session.add(f)
            faculty_objs.append(f)
        db.session.flush()
        depts["CSE"].hod_faculty_id = faculty_objs[0].id

        # 8. Students (synthetic)
        student_specs = [
            ("24CSE1001", "Aarav", "Sharma", depts["CSE"].id, progs["BTECH-CSE"].id, 5),
            ("24CSE1002", "Diya", "Patel", depts["CSE"].id, progs["BTECH-CSE"].id, 5),
            ("24CSE1003", "Kabir", "Verma", depts["CSE"].id, progs["BTECH-CSE"].id, 5),
            ("24CSE1004", "Meera", "Iyer", depts["CSE"].id, progs["BTECH-CSE"].id, 5),
            ("24CSE1005", "Rohan", "Kulkarni", depts["CSE"].id, progs["BTECH-CSE"].id, 5),
            ("24ECE2001", "Ishita", "Sen", depts["ECE"].id, progs["BTECH-ECE"].id, 5),
            ("24ECE2002", "Arjun", "Reddy", depts["ECE"].id, progs["BTECH-ECE"].id, 5),
            ("24ME3001", "Neha", "Joshi", depts["ME"].id, progs["BTECH-ME"].id, 5),
        ]
        student_objs = []
        for roll, fn, ln, d_id, p_id, sem_no in student_specs:
            email = f"{roll.lower()}@campusdb.edu.in"
            u = User(username=roll.lower(), email=email, role_id=roles["student"].id, is_active=True)
            u.set_password(demo_user_password)
            db.session.add(u)
            db.session.flush()
            s = Student(
                user_id=u.id,
                roll_number=roll,
                first_name=fn,
                last_name=ln,
                email=email,
                department_id=d_id,
                program_id=p_id,
                current_semester=sem_no,
                admission_year=2024,
                status="active",
            )
            db.session.add(s)
            student_objs.append(s)
        db.session.flush()

        # 9. Courses & Offerings
        c_dbms = Course(code="CS301", title="Database Management Systems", department_id=depts["CSE"].id, credits=4, semester_level=5, course_type="core")
        c_os = Course(code="CS302", title="Operating Systems", department_id=depts["CSE"].id, credits=4, semester_level=5, course_type="core")
        c_dsp = Course(code="EC301", title="Digital Signal Processing", department_id=depts["ECE"].id, credits=4, semester_level=5, course_type="core")
        c_thermo = Course(code="ME301", title="Applied Thermodynamics", department_id=depts["ME"].id, credits=3, semester_level=5, course_type="core")
        db.session.add_all([c_dbms, c_os, c_dsp, c_thermo])
        db.session.flush()

        off_dbms = CourseOffering(course_id=c_dbms.id, semester_id=sem_curr.id, faculty_id=faculty_objs[0].id, section="A", max_capacity=60)
        off_os = CourseOffering(course_id=c_os.id, semester_id=sem_curr.id, faculty_id=faculty_objs[1].id, section="A", max_capacity=60)
        off_dsp = CourseOffering(course_id=c_dsp.id, semester_id=sem_curr.id, faculty_id=faculty_objs[2].id, section="A", max_capacity=60)
        off_thermo = CourseOffering(course_id=c_thermo.id, semester_id=sem_curr.id, faculty_id=faculty_objs[3].id, section="A", max_capacity=60)
        db.session.add_all([off_dbms, off_os, off_dsp, off_thermo])
        db.session.flush()

        # 10. Enrollments
        enr_dbms = []
        for s in student_objs[:5]:
            e = Enrollment(student_id=s.id, offering_id=off_dbms.id, status="enrolled")
            db.session.add(e)
            enr_dbms.append(e)
        for s in student_objs[:4]:
            db.session.add(Enrollment(student_id=s.id, offering_id=off_os.id, status="enrolled"))
        for s in student_objs[5:7]:
            db.session.add(Enrollment(student_id=s.id, offering_id=off_dsp.id, status="enrolled"))
        db.session.add(Enrollment(student_id=student_objs[7].id, offering_id=off_thermo.id, status="enrolled"))
        db.session.flush()

        # 11. Attendance (5 sessions for DBMS; Kabir has <75% to demonstrate shortage alert)
        base_day = date(2026, 8, 3)
        for idx in range(5):
            att_d = base_day + timedelta(days=idx * 2)
            for s_idx, enr in enumerate(enr_dbms):
                status = "absent" if (s_idx == 2 and idx >= 2) else "present"
                db.session.add(
                    Attendance(
                        enrollment_id=enr.id,
                        attendance_date=att_d,
                        status=status,
                        marked_by_id=admin_user.id,
                    )
                )

        # 12. Examinations, Assessments, and Marks
        exam_mid = Examination(
            name="Mid-Term Examination 2026-ODD",
            exam_type="mid_term",
            semester_id=sem_curr.id,
            start_date=date(2026, 9, 21),
            end_date=date(2026, 9, 26),
            is_published=True,
        )
        db.session.add(exam_mid)
        db.session.flush()

        assess_dbms = Assessment(
            examination_id=exam_mid.id,
            offering_id=off_dbms.id,
            title="Mid-Term Theory Paper",
            max_marks=50.0,
            passing_marks=20.0,
            weightage_percent=30.0,
            exam_date=date(2026, 9, 21),
        )
        db.session.add(assess_dbms)
        db.session.flush()

        sample_scores = [46.0, 41.5, 33.0, 48.0, 18.0]
        for s_obj, score in zip(student_objs[:5], sample_scores):
            db.session.add(
                Marks(
                    assessment_id=assess_dbms.id,
                    student_id=s_obj.id,
                    marks_obtained=score,
                    grade=compute_grade(score, assess_dbms.max_marks, assess_dbms.passing_marks),
                    entered_by_id=admin_user.id,
                )
            )

        # 13. Timetable Slots
        db.session.add_all(
            [
                Timetable(offering_id=off_dbms.id, classroom_id=rooms[0].id, day_of_week=1, start_time=time(9, 0), end_time=time(10, 0)),
                Timetable(offering_id=off_dbms.id, classroom_id=rooms[0].id, day_of_week=3, start_time=time(9, 0), end_time=time(10, 0)),
                Timetable(offering_id=off_os.id, classroom_id=rooms[1].id, day_of_week=1, start_time=time(10, 0), end_time=time(11, 0)),
                Timetable(offering_id=off_dsp.id, classroom_id=rooms[3].id, day_of_week=2, start_time=time(11, 0), end_time=time(12, 0)),
                Timetable(offering_id=off_thermo.id, classroom_id=rooms[1].id, day_of_week=4, start_time=time(14, 0), end_time=time(15, 0)),
            ]
        )

        log_audit("SEED", "System", None, "Seeded synthetic CampusDB demonstration dataset.")
        db.session.commit()
        sync_database_views()
        print("Synthetic demo dataset seeded successfully.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed synthetic CampusDB demo data.")
    parser.add_argument("--admin-password", help="Password for demo admin account")
    parser.add_argument("--demo-password", help="Password for demo faculty/student accounts")
    args = parser.parse_args()

    adm_pw, _ = _resolve_password(args.admin_password, "DEMO_ADMIN_PASSWORD", "admin")
    usr_pw, _ = _resolve_password(args.demo_password, "DEMO_USER_PASSWORD", "faculty/student")
    seed_all(adm_pw, usr_pw)
