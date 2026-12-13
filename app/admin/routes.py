"""Admin dashboard, user access control, academic setup, and audit log routes."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.models.academic import Classroom, Course, CourseOffering, Department, Semester
from app.models.auth import AuditLog, User
from app.models.operations import Attendance, Enrollment, Examination, Marks
from app.models.people import Faculty, Student
from app.services.audit import log_audit
from app.services.security import admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@login_required
def dashboard():
    """Role-aware institutional dashboard."""
    current_semester = Semester.query.filter_by(is_current=True).first()

    if current_user.has_role("student") and current_user.student_profile:
        student = current_user.student_profile
        enrollments = (
            Enrollment.query.filter_by(student_id=student.id, status="enrolled")
            .join(CourseOffering)
            .all()
        )
        attendance_summary = []
        for enr in enrollments:
            total = Attendance.query.filter_by(enrollment_id=enr.id).count()
            attended = Attendance.query.filter(
                Attendance.enrollment_id == enr.id,
                Attendance.status.in_(["present", "late", "excused"]),
            ).count()
            pct = round((attended / total) * 100.0, 1) if total > 0 else 100.0
            attendance_summary.append(
                {
                    "course": enr.offering.course,
                    "section": enr.offering.section,
                    "total": total,
                    "attended": attended,
                    "percentage": pct,
                }
            )
        recent_marks = (
            Marks.query.filter_by(student_id=student.id)
            .order_by(Marks.updated_at.desc())
            .limit(8)
            .all()
        )
        return render_template(
            "admin/dashboard_student.html",
            student=student,
            current_semester=current_semester,
            attendance_summary=attendance_summary,
            recent_marks=recent_marks,
        )

    if current_user.has_role("faculty") and current_user.faculty_profile:
        faculty = current_user.faculty_profile
        offerings = CourseOffering.query.filter_by(faculty_id=faculty.id).all()
        total_students = (
            db.session.query(func.count(func.distinct(Enrollment.student_id)))
            .join(CourseOffering, Enrollment.offering_id == CourseOffering.id)
            .filter(CourseOffering.faculty_id == faculty.id, Enrollment.status == "enrolled")
            .scalar()
            or 0
        )
        return render_template(
            "admin/dashboard_faculty.html",
            faculty=faculty,
            current_semester=current_semester,
            offerings=offerings,
            total_students=total_students,
        )

    # Admin dashboard
    stats = {
        "students": Student.query.filter_by(status="active").count(),
        "faculty": Faculty.query.filter_by(is_active=True).count(),
        "departments": Department.query.count(),
        "courses": Course.query.filter_by(is_active=True).count(),
        "offerings": CourseOffering.query.count(),
        "enrollments": Enrollment.query.filter_by(status="enrolled").count(),
        "examinations": Examination.query.count(),
    }
    dept_distribution = (
        db.session.query(Department.code, Department.name, func.count(Student.id))
        .outerjoin(Student, (Student.department_id == Department.id) & (Student.status == "active"))
        .group_by(Department.id, Department.code, Department.name)
        .order_by(Department.code)
        .all()
    )
    recent_audits = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(10).all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        current_semester=current_semester,
        dept_distribution=dept_distribution,
        recent_audits=recent_audits,
    )


@admin_bp.route("/admin/users")
@admin_required
def users_list():
    """List system user accounts for activation/deactivation."""
    users = User.query.order_by(User.id.asc()).all()
    return render_template("admin/users.html", users=users)


@admin_bp.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user_status(user_id: int):
    """Activate or deactivate a user account."""
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("You cannot deactivate your own active session account.", "warning")
        return redirect(url_for("admin.users_list"))

    user.is_active = not user.is_active
    state_str = "activated" if user.is_active else "deactivated"
    log_audit("UPDATE", "User", user.id, f"Account {user.username} {state_str}.")
    db.session.commit()
    flash(f"User {user.username} has been {state_str}.", "success")
    return redirect(url_for("admin.users_list"))


@admin_bp.route("/admin/audit-logs")
@admin_required
def audit_logs():
    """View immutable audit trail with optional action/entity filter."""
    action_filter = request.args.get("action", "").strip()
    entity_filter = request.args.get("entity", "").strip()

    query = AuditLog.query
    if action_filter:
        query = query.filter(AuditLog.action == action_filter.upper())
    if entity_filter:
        query = query.filter(AuditLog.entity_type == entity_filter)

    logs = query.order_by(AuditLog.created_at.desc()).limit(150).all()
    actions = [r[0] for r in db.session.query(AuditLog.action).distinct().all()]
    entities = [r[0] for r in db.session.query(AuditLog.entity_type).distinct().all()]
    return render_template(
        "admin/audit_logs.html",
        logs=logs,
        actions=actions,
        entities=entities,
        action_filter=action_filter,
        entity_filter=entity_filter,
    )


@admin_bp.route("/admin/semesters", methods=["GET", "POST"])
@admin_required
def semesters():
    """Manage academic semesters and active term."""
    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        name = request.form.get("name", "").strip()
        academic_year = request.form.get("academic_year", "").strip()
        term_number = request.form.get("term_number", type=int)
        start_raw = request.form.get("start_date", "")
        end_raw = request.form.get("end_date", "")
        is_current = request.form.get("is_current") == "on"

        try:
            start_d = date.fromisoformat(start_raw)
            end_d = date.fromisoformat(end_raw)
            if end_d <= start_d:
                raise ValueError("End date must be after start date.")
            if not code or not name or not academic_year or not term_number:
                raise ValueError("All semester fields are required.")
            if Semester.query.filter_by(code=code).first():
                raise ValueError(f"Semester code '{code}' already exists.")

            if is_current:
                Semester.query.update({Semester.is_current: False})

            sem = Semester(
                code=code,
                name=name,
                academic_year=academic_year,
                term_number=term_number,
                start_date=start_d,
                end_date=end_d,
                is_current=is_current,
            )
            db.session.add(sem)
            db.session.flush()
            log_audit("CREATE", "Semester", sem.id, f"Created semester {sem.code}.")
            db.session.commit()
            flash(f"Semester {sem.code} created.", "success")
            return redirect(url_for("admin.semesters"))
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not create semester: {exc}", "danger")

    all_semesters = Semester.query.order_by(Semester.start_date.desc()).all()
    classrooms = Classroom.query.order_by(Classroom.room_code).all()
    return render_template("admin/semesters.html", semesters=all_semesters, classrooms=classrooms)


@admin_bp.route("/admin/classrooms", methods=["POST"])
@admin_required
def create_classroom():
    """Add a new physical classroom."""
    room_code = request.form.get("room_code", "").strip().upper()
    building = request.form.get("building", "").strip()
    capacity = request.form.get("capacity", type=int) or 60
    room_type = request.form.get("room_type", "lecture").strip()

    try:
        if not room_code or not building or capacity <= 0:
            raise ValueError("Valid room code, building, and positive capacity are required.")
        if Classroom.query.filter_by(room_code=room_code).first():
            raise ValueError(f"Classroom {room_code} already exists.")
        room = Classroom(
            room_code=room_code,
            building=building,
            capacity=capacity,
            room_type=room_type,
        )
        db.session.add(room)
        db.session.flush()
        log_audit("CREATE", "Classroom", room.id, f"Added classroom {room.room_code}.")
        db.session.commit()
        flash(f"Classroom {room.room_code} added.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not add classroom: {exc}", "danger")
    return redirect(url_for("admin.semesters"))
