"""Examination, Assessment, and Marks management routes."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.academic import CourseOffering, Semester
from app.models.operations import Assessment, Enrollment, Examination, Marks
from app.models.people import Student
from app.services.audit import log_audit
from app.services.grading import GRADING_SCALE, compute_grade
from app.services.security import admin_required, faculty_or_admin_required

examinations_bp = Blueprint("examinations", __name__, url_prefix="/examinations")


@examinations_bp.route("/")
@login_required
def index():
    """List examinations, assessments, and student results."""
    exams = Examination.query.order_by(Examination.start_date.desc()).all()
    semesters = Semester.query.order_by(Semester.start_date.desc()).all()

    if current_user.has_role("student") and current_user.student_profile:
        student = current_user.student_profile
        marks_records = (
            Marks.query.filter_by(student_id=student.id)
            .join(Assessment)
            .join(Examination)
            .filter(Examination.is_published.is_(True))
            .all()
        )
        return render_template(
            "examinations/index.html",
            exams=exams,
            semesters=semesters,
            assessments=[],
            marks_records=marks_records,
            grading_scale=GRADING_SCALE,
            is_student=True,
        )

    assessments_q = Assessment.query.join(Examination).join(CourseOffering)
    if current_user.has_role("faculty") and current_user.faculty_profile:
        assessments_q = assessments_q.filter(
            CourseOffering.faculty_id == current_user.faculty_profile.id
        )
    assessments = assessments_q.order_by(Examination.start_date.desc(), Assessment.id.asc()).all()
    offerings = (
        CourseOffering.query.filter_by(faculty_id=current_user.faculty_profile.id).all()
        if current_user.has_role("faculty") and current_user.faculty_profile
        else CourseOffering.query.all()
    )

    return render_template(
        "examinations/index.html",
        exams=exams,
        semesters=semesters,
        assessments=assessments,
        offerings=offerings,
        marks_records=[],
        grading_scale=GRADING_SCALE,
        is_student=False,
    )


@examinations_bp.route("/create", methods=["POST"])
@admin_required
def create_examination():
    """Create a new examination cycle."""
    name = request.form.get("name", "").strip()
    exam_type = request.form.get("exam_type", "mid_term").strip()
    semester_id = request.form.get("semester_id", type=int)
    start_raw = request.form.get("start_date", "")
    end_raw = request.form.get("end_date", "")

    try:
        start_d = date.fromisoformat(start_raw)
        end_d = date.fromisoformat(end_raw)
        if not name or not semester_id:
            raise ValueError("Examination name and semester are required.")
        if end_d < start_d:
            raise ValueError("End date must be on or after start date.")
        exam = Examination(
            name=name,
            exam_type=exam_type,
            semester_id=semester_id,
            start_date=start_d,
            end_date=end_d,
            is_published=False,
        )
        db.session.add(exam)
        db.session.flush()
        log_audit("CREATE", "Examination", exam.id, f"Created examination {exam.name}.")
        db.session.commit()
        flash(f"Examination '{exam.name}' created.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not create examination: {exc}", "danger")
    return redirect(url_for("examinations.index"))


@examinations_bp.route("/<int:exam_id>/toggle-publish", methods=["POST"])
@admin_required
def toggle_publish(exam_id: int):
    """Publish or unpublish an examination's results."""
    exam = db.get_or_404(Examination, exam_id)
    exam.is_published = not exam.is_published
    state = "published" if exam.is_published else "unpublished"
    log_audit("UPDATE", "Examination", exam.id, f"Examination {exam.name} {state}.")
    db.session.commit()
    flash(f"Examination '{exam.name}' {state}.", "info")
    return redirect(url_for("examinations.index"))


@examinations_bp.route("/assessments/create", methods=["POST"])
@faculty_or_admin_required
def create_assessment():
    """Define an assessment for a course offering."""
    examination_id = request.form.get("examination_id", type=int)
    offering_id = request.form.get("offering_id", type=int)
    title = request.form.get("title", "").strip()
    max_marks = request.form.get("max_marks", type=float)
    passing_marks = request.form.get("passing_marks", type=float)
    weightage_percent = request.form.get("weightage_percent", type=float) or 100.0
    exam_date_raw = request.form.get("exam_date", "").strip()

    try:
        if not all([examination_id, offering_id, title]) or max_marks is None or passing_marks is None:
            raise ValueError("All assessment fields are required.")
        if max_marks <= 0:
            raise ValueError("Maximum marks must be positive.")
        if passing_marks < 0 or passing_marks > max_marks:
            raise ValueError("Passing marks must be between 0 and maximum marks.")
        if weightage_percent <= 0 or weightage_percent > 100:
            raise ValueError("Weightage must be between 0 and 100.")

        offering = db.get_or_404(CourseOffering, offering_id)
        if (
            current_user.has_role("faculty")
            and current_user.faculty_profile
            and offering.faculty_id != current_user.faculty_profile.id
        ):
            abort(403)

        exam_d = date.fromisoformat(exam_date_raw) if exam_date_raw else None
        assessment = Assessment(
            examination_id=examination_id,
            offering_id=offering_id,
            title=title,
            max_marks=max_marks,
            passing_marks=passing_marks,
            weightage_percent=weightage_percent,
            exam_date=exam_d,
        )
        db.session.add(assessment)
        db.session.flush()
        log_audit("CREATE", "Assessment", assessment.id, f"Created assessment {assessment.title}.")
        db.session.commit()
        flash(f"Assessment '{assessment.title}' created.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not create assessment: {exc}", "danger")
    return redirect(url_for("examinations.index"))


@examinations_bp.route("/assessments/<int:assessment_id>/marks", methods=["GET", "POST"])
@faculty_or_admin_required
def enter_marks(assessment_id: int):
    """Enter or update student marks for an assessment with max_marks validation."""
    assessment = db.get_or_404(Assessment, assessment_id)
    if (
        current_user.has_role("faculty")
        and current_user.faculty_profile
        and assessment.offering.faculty_id != current_user.faculty_profile.id
    ):
        abort(403)

    enrollments = (
        Enrollment.query.filter_by(offering_id=assessment.offering_id, status="enrolled")
        .join(Student)
        .order_by(Student.roll_number.asc())
        .all()
    )
    existing_marks = {
        m.student_id: m for m in Marks.query.filter_by(assessment_id=assessment.id).all()
    }

    if request.method == "POST":
        try:
            updated = 0
            for enr in enrollments:
                raw_val = request.form.get(f"marks_{enr.student_id}", "").strip()
                remarks = request.form.get(f"remarks_{enr.student_id}", "").strip()
                if raw_val == "":
                    continue

                score = float(raw_val)
                if score < 0 or score > assessment.max_marks:
                    raise ValueError(
                        f"Invalid marks ({score}) for {enr.student.roll_number}: "
                        f"must be between 0 and {assessment.max_marks}."
                    )

                grade = compute_grade(score, assessment.max_marks, assessment.passing_marks)
                record = existing_marks.get(enr.student_id)
                if record:
                    record.marks_obtained = score
                    record.grade = grade
                    record.remarks = remarks
                    record.entered_by_id = current_user.id
                else:
                    db.session.add(
                        Marks(
                            assessment_id=assessment.id,
                            student_id=enr.student_id,
                            marks_obtained=score,
                            grade=grade,
                            remarks=remarks,
                            entered_by_id=current_user.id,
                        )
                    )
                updated += 1

            log_audit(
                "UPDATE",
                "Marks",
                assessment.id,
                f"Entered/updated marks for {updated} students in {assessment.title}.",
            )
            db.session.commit()
            flash(f"Saved marks for {updated} students.", "success")
            return redirect(url_for("examinations.enter_marks", assessment_id=assessment.id))
        except Exception as exc:
            db.session.rollback()
            flash(f"Marks validation error: {exc}", "danger")

    return render_template(
        "examinations/marks.html",
        assessment=assessment,
        enrollments=enrollments,
        existing_marks=existing_marks,
    )
