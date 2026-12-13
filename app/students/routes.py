"""Student management routes: CRUD, search/filtering, profile, and CSV export."""

from __future__ import annotations

import csv
import io

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.extensions import db
from app.models.academic import Department, Program
from app.models.auth import Role, User
from app.models.operations import Attendance, Enrollment, Marks
from app.models.people import Student
from app.services.audit import log_audit
from app.services.security import admin_required, faculty_or_admin_required, validate_password_strength

students_bp = Blueprint("students", __name__, url_prefix="/students")


@students_bp.route("/")
@faculty_or_admin_required
def list_students():
    """List students with search, department, and status filters."""
    q = request.args.get("q", "").strip()
    dept_id = request.args.get("department_id", type=int)
    status = request.args.get("status", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Student.query.join(Department).join(Program)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Student.roll_number.ilike(pattern),
                Student.first_name.ilike(pattern),
                Student.last_name.ilike(pattern),
                Student.email.ilike(pattern),
            )
        )
    if dept_id:
        query = query.filter(Student.department_id == dept_id)
    if status:
        query = query.filter(Student.status == status)

    pagination = query.order_by(Student.roll_number.asc()).paginate(
        page=page, per_page=15, error_out=False
    )
    departments = Department.query.order_by(Department.code).all()
    return render_template(
        "students/list.html",
        students=pagination.items,
        pagination=pagination,
        departments=departments,
        q=q,
        dept_id=dept_id,
        status=status,
    )


@students_bp.route("/export.csv")
@faculty_or_admin_required
def export_csv():
    """Export filtered student directory as CSV."""
    q = request.args.get("q", "").strip()
    dept_id = request.args.get("department_id", type=int)
    status = request.args.get("status", "").strip()

    query = Student.query.join(Department).join(Program)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Student.roll_number.ilike(pattern),
                Student.first_name.ilike(pattern),
                Student.last_name.ilike(pattern),
                Student.email.ilike(pattern),
            )
        )
    if dept_id:
        query = query.filter(Student.department_id == dept_id)
    if status:
        query = query.filter(Student.status == status)

    rows = query.order_by(Student.roll_number.asc()).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Roll Number", "First Name", "Last Name", "Email", "Department", "Program", "Semester", "Admission Year", "Status"]
    )
    for s in rows:
        writer.writerow(
            [
                s.roll_number,
                s.first_name,
                s.last_name,
                s.email,
                s.department.code,
                s.program.code,
                s.current_semester,
                s.admission_year,
                s.status,
            ]
        )

    log_audit("EXPORT", "Student", None, f"Exported {len(rows)} student records to CSV.", commit=True)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=campusdb_students.csv"},
    )


@students_bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_student():
    """Create a new student profile and linked user account atomically."""
    departments = Department.query.order_by(Department.code).all()
    programs = Program.query.order_by(Program.code).all()

    if request.method == "POST":
        roll_number = request.form.get("roll_number", "").strip().upper()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        department_id = request.form.get("department_id", type=int)
        program_id = request.form.get("program_id", type=int)
        current_semester = request.form.get("current_semester", type=int) or 1
        admission_year = request.form.get("admission_year", type=int) or 2024
        username = request.form.get("username", "").strip().lower() or roll_number.lower()
        raw_password = request.form.get("password", "")

        try:
            if not all([roll_number, first_name, last_name, email, department_id, program_id]):
                raise ValueError("All required student fields must be filled.")
            ok, msg = validate_password_strength(raw_password)
            if not ok:
                raise ValueError(msg)
            if Student.query.filter_by(roll_number=roll_number).first():
                raise ValueError(f"Roll number '{roll_number}' already exists.")
            if User.query.filter((User.username == username) | (User.email == email)).first():
                raise ValueError("Username or email is already registered.")

            student_role = Role.query.filter_by(name="student").first()
            if not student_role:
                raise RuntimeError("System role 'student' is not initialized.")

            user = User(username=username, email=email, role_id=student_role.id, is_active=True)
            user.set_password(raw_password)
            db.session.add(user)
            db.session.flush()

            student = Student(
                user_id=user.id,
                roll_number=roll_number,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                department_id=department_id,
                program_id=program_id,
                current_semester=current_semester,
                admission_year=admission_year,
                status="active",
            )
            db.session.add(student)
            db.session.flush()
            log_audit("CREATE", "Student", student.id, f"Created student {student.roll_number}.")
            db.session.commit()
            flash(f"Student {student.full_name} ({student.roll_number}) created.", "success")
            return redirect(url_for("students.view_student", student_id=student.id))
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not create student: {exc}", "danger")

    return render_template("students/form.html", student=None, departments=departments, programs=programs)


@students_bp.route("/<int:student_id>")
@login_required
def view_student(student_id: int):
    """View student profile, enrollment history, attendance summary, and exam results."""
    student = db.get_or_404(Student, student_id)
    if current_user.has_role("student") and (
        not current_user.student_profile or current_user.student_profile.id != student.id
    ):
        abort(403)

    enrollments = Enrollment.query.filter_by(student_id=student.id).all()
    attendance_rows = []
    for enr in enrollments:
        total = Attendance.query.filter_by(enrollment_id=enr.id).count()
        attended = Attendance.query.filter(
            Attendance.enrollment_id == enr.id,
            Attendance.status.in_(["present", "late", "excused"]),
        ).count()
        pct = round((attended / total) * 100.0, 1) if total > 0 else 100.0
        attendance_rows.append(
            {
                "enrollment": enr,
                "total": total,
                "attended": attended,
                "percentage": pct,
            }
        )

    marks_records = Marks.query.filter_by(student_id=student.id).all()
    return render_template(
        "students/detail.html",
        student=student,
        enrollments=enrollments,
        attendance_rows=attendance_rows,
        marks_records=marks_records,
    )


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_student(student_id: int):
    """Edit student details."""
    student = db.get_or_404(Student, student_id)
    departments = Department.query.order_by(Department.code).all()
    programs = Program.query.order_by(Program.code).all()

    if request.method == "POST":
        try:
            student.first_name = request.form.get("first_name", "").strip()
            student.last_name = request.form.get("last_name", "").strip()
            new_email = request.form.get("email", "").strip().lower()
            student.phone = request.form.get("phone", "").strip()
            student.department_id = request.form.get("department_id", type=int)
            student.program_id = request.form.get("program_id", type=int)
            student.current_semester = request.form.get("current_semester", type=int) or 1
            student.admission_year = request.form.get("admission_year", type=int) or 2024
            student.status = request.form.get("status", "active").strip()

            if not student.first_name or not student.last_name or not new_email:
                raise ValueError("First name, last name, and email are required.")

            student.email = new_email
            student.user.email = new_email
            student.user.is_active = student.status == "active"

            log_audit("UPDATE", "Student", student.id, f"Updated student {student.roll_number}.")
            db.session.commit()
            flash("Student profile updated.", "success")
            return redirect(url_for("students.view_student", student_id=student.id))
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not update student: {exc}", "danger")

    return render_template("students/form.html", student=student, departments=departments, programs=programs)


@students_bp.route("/<int:student_id>/deactivate", methods=["POST"])
@admin_required
def deactivate_student(student_id: int):
    """Deactivate or reactivate a student and their login account."""
    student = db.get_or_404(Student, student_id)
    if student.status == "active":
        student.status = "inactive"
        student.user.is_active = False
        action_msg = "deactivated"
    else:
        student.status = "active"
        student.user.is_active = True
        action_msg = "reactivated"

    log_audit("UPDATE", "Student", student.id, f"Student {student.roll_number} {action_msg}.")
    db.session.commit()
    flash(f"Student {student.roll_number} {action_msg}.", "info")
    return redirect(url_for("students.view_student", student_id=student.id))
