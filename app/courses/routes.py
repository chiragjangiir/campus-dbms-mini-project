"""Department, Program, Course, CourseOffering, and Enrollment management routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.academic import Course, CourseOffering, Department, Program, Semester
from app.models.operations import Enrollment
from app.models.people import Faculty, Student
from app.services.audit import log_audit
from app.services.security import admin_required

courses_bp = Blueprint("courses", __name__, url_prefix="/courses")


@courses_bp.route("/")
@login_required
def list_courses():
    """List courses, departments, and active course offerings."""
    dept_id = request.args.get("department_id", type=int)
    courses_q = Course.query.join(Department)
    if dept_id:
        courses_q = courses_q.filter(Course.department_id == dept_id)

    courses = courses_q.order_by(Course.code.asc()).all()
    departments = Department.query.order_by(Department.code.asc()).all()
    programs = Program.query.order_by(Program.code.asc()).all()
    offerings = (
        CourseOffering.query.join(Course)
        .join(Semester)
        .order_by(Semester.start_date.desc(), Course.code.asc())
        .all()
    )
    enrollment_counts = dict(
        db.session.query(Enrollment.offering_id, func.count(Enrollment.id))
        .filter(Enrollment.status == "enrolled")
        .group_by(Enrollment.offering_id)
        .all()
    )
    semesters = Semester.query.order_by(Semester.start_date.desc()).all()
    faculty_list = Faculty.query.filter_by(is_active=True).order_by(Faculty.first_name).all()

    return render_template(
        "courses/index.html",
        courses=courses,
        departments=departments,
        programs=programs,
        offerings=offerings,
        enrollment_counts=enrollment_counts,
        semesters=semesters,
        faculty_list=faculty_list,
        dept_id=dept_id,
    )


@courses_bp.route("/departments", methods=["POST"])
@admin_required
def create_department():
    """Create a new academic department."""
    code = request.form.get("code", "").strip().upper()
    name = request.form.get("name", "").strip()
    building = request.form.get("building", "Main Academic Block").strip()

    try:
        if not code or not name:
            raise ValueError("Department code and name are required.")
        if Department.query.filter((Department.code == code) | (Department.name == name)).first():
            raise ValueError(f"Department '{code}' or '{name}' already exists.")
        dept = Department(code=code, name=name, building=building)
        db.session.add(dept)
        db.session.flush()
        log_audit("CREATE", "Department", dept.id, f"Created department {dept.code}.")
        db.session.commit()
        flash(f"Department {dept.code} created.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not create department: {exc}", "danger")
    return redirect(url_for("courses.list_courses"))


@courses_bp.route("/departments/<int:dept_id>/edit", methods=["POST"])
@admin_required
def edit_department(dept_id: int):
    """Update department details."""
    dept = db.get_or_404(Department, dept_id)
    try:
        dept.name = request.form.get("name", dept.name).strip()
        dept.building = request.form.get("building", dept.building).strip()
        hod_id = request.form.get("hod_faculty_id", type=int)
        dept.hod_faculty_id = hod_id if hod_id else None
        log_audit("UPDATE", "Department", dept.id, f"Updated department {dept.code}.")
        db.session.commit()
        flash(f"Department {dept.code} updated.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not update department: {exc}", "danger")
    return redirect(url_for("courses.list_courses"))


@courses_bp.route("/programs", methods=["POST"])
@admin_required
def create_program():
    """Create a new degree program."""
    code = request.form.get("code", "").strip().upper()
    name = request.form.get("name", "").strip()
    department_id = request.form.get("department_id", type=int)
    duration_years = request.form.get("duration_years", type=int) or 4
    total_credits = request.form.get("total_credits", type=int) or 160

    try:
        if not all([code, name, department_id]):
            raise ValueError("Program code, name, and department are required.")
        prog = Program(
            code=code,
            name=name,
            department_id=department_id,
            duration_years=duration_years,
            total_credits=total_credits,
        )
        db.session.add(prog)
        db.session.flush()
        log_audit("CREATE", "Program", prog.id, f"Created program {prog.code}.")
        db.session.commit()
        flash(f"Program {prog.code} created.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not create program: {exc}", "danger")
    return redirect(url_for("courses.list_courses"))


@courses_bp.route("/new", methods=["POST"])
@admin_required
def create_course():
    """Create a new catalog course."""
    code = request.form.get("code", "").strip().upper()
    title = request.form.get("title", "").strip()
    department_id = request.form.get("department_id", type=int)
    credits = request.form.get("credits", type=int) or 4
    semester_level = request.form.get("semester_level", type=int) or 1
    course_type = request.form.get("course_type", "core").strip()
    description = request.form.get("description", "").strip()

    try:
        if not all([code, title, department_id]):
            raise ValueError("Course code, title, and department are required.")
        if Course.query.filter_by(code=code).first():
            raise ValueError(f"Course code '{code}' already exists.")
        course = Course(
            code=code,
            title=title,
            department_id=department_id,
            credits=credits,
            semester_level=semester_level,
            course_type=course_type,
            description=description,
        )
        db.session.add(course)
        db.session.flush()
        log_audit("CREATE", "Course", course.id, f"Created course {course.code}.")
        db.session.commit()
        flash(f"Course {course.code} added.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not create course: {exc}", "danger")
    return redirect(url_for("courses.list_courses"))


@courses_bp.route("/offerings", methods=["POST"])
@admin_required
def create_offering():
    """Create a semester course offering with assigned faculty."""
    course_id = request.form.get("course_id", type=int)
    semester_id = request.form.get("semester_id", type=int)
    faculty_id = request.form.get("faculty_id", type=int)
    section = request.form.get("section", "A").strip().upper() or "A"
    max_capacity = request.form.get("max_capacity", type=int) or 60

    try:
        if not all([course_id, semester_id, faculty_id]):
            raise ValueError("Course, semester, and faculty are required.")
        offering = CourseOffering(
            course_id=course_id,
            semester_id=semester_id,
            faculty_id=faculty_id,
            section=section,
            max_capacity=max_capacity,
        )
        db.session.add(offering)
        db.session.flush()
        log_audit("CREATE", "CourseOffering", offering.id, f"Created offering {offering.label}.")
        db.session.commit()
        flash("Course offering created.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("This course offering (course + semester + section) already exists.", "danger")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not create offering: {exc}", "danger")
    return redirect(url_for("courses.list_courses"))


@courses_bp.route("/offerings/<int:offering_id>/enrollments", methods=["GET", "POST"])
@login_required
def manage_enrollments(offering_id: int):
    """View and manage student enrollments for a course offering."""
    offering = db.get_or_404(CourseOffering, offering_id)

    if request.method == "POST":
        if not current_user.has_role("admin"):
            flash("Only administrators can modify enrollments.", "danger")
            return redirect(url_for("courses.manage_enrollments", offering_id=offering_id))

        student_id = request.form.get("student_id", type=int)
        try:
            if not student_id:
                raise ValueError("Please select a student.")
            active_count = Enrollment.query.filter_by(offering_id=offering.id, status="enrolled").count()
            if active_count >= offering.max_capacity:
                raise ValueError("Course offering has reached maximum capacity.")

            enrollment = Enrollment(student_id=student_id, offering_id=offering.id, status="enrolled")
            db.session.add(enrollment)
            db.session.flush()
            log_audit(
                "CREATE",
                "Enrollment",
                enrollment.id,
                f"Enrolled student_id={student_id} in offering_id={offering.id}.",
            )
            db.session.commit()
            flash("Student enrolled successfully.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Duplicate enrollment blocked: student is already enrolled in this offering.", "warning")
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not enroll student: {exc}", "danger")
        return redirect(url_for("courses.manage_enrollments", offering_id=offering_id))

    enrollments = (
        Enrollment.query.filter_by(offering_id=offering.id)
        .join(Student)
        .order_by(Student.roll_number.asc())
        .all()
    )
    enrolled_ids = {e.student_id for e in enrollments}
    available_students = (
        Student.query.filter(Student.status == "active", ~Student.id.in_(enrolled_ids) if enrolled_ids else True)
        .order_by(Student.roll_number.asc())
        .all()
    )
    return render_template(
        "courses/enrollments.html",
        offering=offering,
        enrollments=enrollments,
        available_students=available_students,
    )


@courses_bp.route("/enrollments/<int:enrollment_id>/drop", methods=["POST"])
@admin_required
def drop_enrollment(enrollment_id: int):
    """Mark an enrollment as dropped."""
    enrollment = db.get_or_404(Enrollment, enrollment_id)
    offering_id = enrollment.offering_id
    enrollment.status = "dropped"
    log_audit("UPDATE", "Enrollment", enrollment.id, f"Dropped enrollment {enrollment.id}.")
    db.session.commit()
    flash("Enrollment marked as dropped.", "info")
    return redirect(url_for("courses.manage_enrollments", offering_id=offering_id))
