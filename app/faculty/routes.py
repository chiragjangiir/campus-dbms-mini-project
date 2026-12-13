"""Faculty management routes: directory, CRUD, profile, and assigned courses."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app.extensions import db
from app.models.academic import CourseOffering, Department
from app.models.auth import Role, User
from app.models.operations import Enrollment
from app.models.people import Faculty
from app.services.audit import log_audit
from app.services.security import admin_required, faculty_or_admin_required, validate_password_strength

faculty_bp = Blueprint("faculty", __name__, url_prefix="/faculty")


@faculty_bp.route("/")
@faculty_or_admin_required
def list_faculty():
    """List faculty members with optional department filter."""
    dept_id = request.args.get("department_id", type=int)
    query = Faculty.query.join(Department)
    if dept_id:
        query = query.filter(Faculty.department_id == dept_id)

    faculty_members = query.order_by(Faculty.employee_code.asc()).all()
    departments = Department.query.order_by(Department.code).all()
    return render_template(
        "faculty/list.html",
        faculty_members=faculty_members,
        departments=departments,
        dept_id=dept_id,
    )


@faculty_bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_faculty():
    """Create a new faculty profile and linked user account."""
    departments = Department.query.order_by(Department.code).all()

    if request.method == "POST":
        employee_code = request.form.get("employee_code", "").strip().upper()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        designation = request.form.get("designation", "Assistant Professor").strip()
        department_id = request.form.get("department_id", type=int)
        joining_raw = request.form.get("joining_date", "").strip()
        username = request.form.get("username", "").strip().lower() or employee_code.lower()
        raw_password = request.form.get("password", "")

        try:
            if not all([employee_code, first_name, last_name, email, department_id]):
                raise ValueError("All required faculty fields must be filled.")
            ok, msg = validate_password_strength(raw_password)
            if not ok:
                raise ValueError(msg)
            if Faculty.query.filter_by(employee_code=employee_code).first():
                raise ValueError(f"Employee code '{employee_code}' already exists.")
            if User.query.filter((User.username == username) | (User.email == email)).first():
                raise ValueError("Username or email is already registered.")

            faculty_role = Role.query.filter_by(name="faculty").first()
            if not faculty_role:
                raise RuntimeError("System role 'faculty' is not initialized.")

            joining_d = date.fromisoformat(joining_raw) if joining_raw else date.today()

            user = User(username=username, email=email, role_id=faculty_role.id, is_active=True)
            user.set_password(raw_password)
            db.session.add(user)
            db.session.flush()

            faculty = Faculty(
                user_id=user.id,
                employee_code=employee_code,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                designation=designation,
                department_id=department_id,
                joining_date=joining_d,
                is_active=True,
            )
            db.session.add(faculty)
            db.session.flush()
            log_audit("CREATE", "Faculty", faculty.id, f"Created faculty {faculty.employee_code}.")
            db.session.commit()
            flash(f"Faculty {faculty.full_name} ({faculty.employee_code}) added.", "success")
            return redirect(url_for("faculty.view_faculty", faculty_id=faculty.id))
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not create faculty: {exc}", "danger")

    return render_template("faculty/form.html", faculty=None, departments=departments)


@faculty_bp.route("/<int:faculty_id>")
@login_required
def view_faculty(faculty_id: int):
    """View faculty profile, assigned course offerings, and enrolled student counts."""
    faculty = db.get_or_404(Faculty, faculty_id)
    offerings = CourseOffering.query.filter_by(faculty_id=faculty.id).all()
    offering_students = {
        off.id: Enrollment.query.filter_by(offering_id=off.id, status="enrolled").all()
        for off in offerings
    }
    return render_template(
        "faculty/detail.html",
        faculty=faculty,
        offerings=offerings,
        offering_students=offering_students,
    )


@faculty_bp.route("/<int:faculty_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_faculty(faculty_id: int):
    """Edit faculty profile."""
    faculty = db.get_or_404(Faculty, faculty_id)
    departments = Department.query.order_by(Department.code).all()

    if request.method == "POST":
        try:
            faculty.first_name = request.form.get("first_name", "").strip()
            faculty.last_name = request.form.get("last_name", "").strip()
            new_email = request.form.get("email", "").strip().lower()
            faculty.phone = request.form.get("phone", "").strip()
            faculty.designation = request.form.get("designation", "Assistant Professor").strip()
            faculty.department_id = request.form.get("department_id", type=int)
            faculty.is_active = request.form.get("is_active") == "on"

            if not faculty.first_name or not faculty.last_name or not new_email:
                raise ValueError("First name, last name, and email are required.")

            faculty.email = new_email
            faculty.user.email = new_email
            faculty.user.is_active = faculty.is_active

            log_audit("UPDATE", "Faculty", faculty.id, f"Updated faculty {faculty.employee_code}.")
            db.session.commit()
            flash("Faculty profile updated.", "success")
            return redirect(url_for("faculty.view_faculty", faculty_id=faculty.id))
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not update faculty: {exc}", "danger")

    return render_template("faculty/form.html", faculty=faculty, departments=departments)
