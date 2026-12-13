"""Attendance management routes: daily class marking, shortage detection, and CSV export."""

from __future__ import annotations

import csv
import io
from datetime import date

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import case, func

from app.extensions import db
from app.models.academic import Course, CourseOffering
from app.models.operations import Attendance, Enrollment
from app.models.people import Student
from app.services.audit import log_audit
from app.services.security import faculty_or_admin_required

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


def _get_accessible_offerings():
    query = CourseOffering.query.join(Course).order_by(Course.code.asc())
    if current_user.has_role("faculty") and current_user.faculty_profile:
        query = query.filter(CourseOffering.faculty_id == current_user.faculty_profile.id)
    return query.all()


@attendance_bp.route("/")
@login_required
def index():
    """Attendance overview with shortage warnings (<75%)."""
    if current_user.has_role("student") and current_user.student_profile:
        student = current_user.student_profile
        enrollments = Enrollment.query.filter_by(student_id=student.id, status="enrolled").all()
        summary = []
        for enr in enrollments:
            total = Attendance.query.filter_by(enrollment_id=enr.id).count()
            attended = Attendance.query.filter(
                Attendance.enrollment_id == enr.id,
                Attendance.status.in_(["present", "late", "excused"]),
            ).count()
            pct = round((attended / total) * 100.0, 2) if total > 0 else 100.0
            summary.append(
                {
                    "student": student,
                    "offering": enr.offering,
                    "total": total,
                    "attended": attended,
                    "percentage": pct,
                    "shortage": total > 0 and pct < 75.0,
                }
            )
        return render_template("attendance/index.html", offerings=[], summary=summary, is_student=True)

    offerings = _get_accessible_offerings()
    selected_offering_id = request.args.get("offering_id", type=int)

    query = (
        db.session.query(
            Student,
            CourseOffering,
            func.count(Attendance.id).label("total_classes"),
            func.sum(
                case((Attendance.status.in_(["present", "late", "excused"]), 1), else_=0)
            ).label("attended_classes"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .join(CourseOffering, CourseOffering.id == Enrollment.offering_id)
        .outerjoin(Attendance, Attendance.enrollment_id == Enrollment.id)
        .filter(Enrollment.status == "enrolled")
    )

    if current_user.has_role("faculty") and current_user.faculty_profile:
        query = query.filter(CourseOffering.faculty_id == current_user.faculty_profile.id)
    if selected_offering_id:
        query = query.filter(CourseOffering.id == selected_offering_id)

    rows = (
        query.group_by(Student.id, CourseOffering.id)
        .order_by(Student.roll_number.asc())
        .all()
    )

    summary = []
    for student, offering, total, attended in rows:
        attended = attended or 0
        pct = round((attended / total) * 100.0, 2) if total > 0 else 100.0
        summary.append(
            {
                "student": student,
                "offering": offering,
                "total": total,
                "attended": attended,
                "percentage": pct,
                "shortage": total > 0 and pct < 75.0,
            }
        )

    return render_template(
        "attendance/index.html",
        offerings=offerings,
        summary=summary,
        selected_offering_id=selected_offering_id,
        is_student=False,
    )


@attendance_bp.route("/mark", methods=["GET", "POST"])
@faculty_or_admin_required
def mark_attendance():
    """Mark attendance for a course offering on a specific date."""
    offerings = _get_accessible_offerings()
    offering_id = request.values.get("offering_id", type=int) or (offerings[0].id if offerings else None)
    date_str = request.values.get("attendance_date", "") or date.today().isoformat()

    try:
        att_date = date.fromisoformat(date_str)
    except ValueError:
        att_date = date.today()
        flash("Invalid date provided; defaulted to today.", "warning")

    selected_offering = db.session.get(CourseOffering, offering_id) if offering_id else None
    if (
        selected_offering
        and current_user.has_role("faculty")
        and current_user.faculty_profile
        and selected_offering.faculty_id != current_user.faculty_profile.id
    ):
        abort(403)

    enrollments = []
    existing_map: dict[int, str] = {}
    if selected_offering:
        enrollments = (
            Enrollment.query.filter_by(offering_id=selected_offering.id, status="enrolled")
            .join(Student)
            .order_by(Student.roll_number.asc())
            .all()
        )
        existing_records = Attendance.query.filter(
            Attendance.enrollment_id.in_([e.id for e in enrollments]),
            Attendance.attendance_date == att_date,
        ).all()
        existing_map = {rec.enrollment_id: rec.status for rec in existing_records}

    if request.method == "POST" and selected_offering:
        allow_overwrite = request.form.get("allow_overwrite") == "1"
        if existing_map and not allow_overwrite:
            flash(
                f"Attendance for {selected_offering.course.code} on {att_date.isoformat()} is already recorded. "
                "Check 'Update existing records' to modify.",
                "warning",
            )
            return redirect(
                url_for(
                    "attendance.mark_attendance",
                    offering_id=selected_offering.id,
                    attendance_date=att_date.isoformat(),
                )
            )

        try:
            saved_count = 0
            for enr in enrollments:
                status = request.form.get(f"status_{enr.id}", "present").strip()
                if status not in ("present", "absent", "late", "excused"):
                    raise ValueError(f"Invalid attendance status '{status}'.")

                existing = Attendance.query.filter_by(
                    enrollment_id=enr.id,
                    attendance_date=att_date,
                ).first()

                if existing:
                    existing.status = status
                    existing.marked_by_id = current_user.id
                else:
                    db.session.add(
                        Attendance(
                            enrollment_id=enr.id,
                            attendance_date=att_date,
                            status=status,
                            marked_by_id=current_user.id,
                        )
                    )
                saved_count += 1

            log_audit(
                "CREATE" if not existing_map else "UPDATE",
                "Attendance",
                selected_offering.id,
                f"Recorded attendance for {saved_count} students on {att_date.isoformat()}.",
            )
            db.session.commit()
            flash(f"Attendance saved for {saved_count} students ({att_date.isoformat()}).", "success")
            return redirect(url_for("attendance.index", offering_id=selected_offering.id))
        except Exception as exc:
            db.session.rollback()
            flash(f"Could not save attendance: {exc}", "danger")

    return render_template(
        "attendance/mark.html",
        offerings=offerings,
        selected_offering=selected_offering,
        att_date=att_date,
        enrollments=enrollments,
        existing_map=existing_map,
    )


@attendance_bp.route("/export.csv")
@faculty_or_admin_required
def export_csv():
    """Export attendance summary as CSV."""
    rows = (
        db.session.query(
            Student.roll_number,
            Student.first_name,
            Student.last_name,
            Course.code,
            CourseOffering.section,
            func.count(Attendance.id).label("total_classes"),
            func.sum(
                case((Attendance.status.in_(["present", "late", "excused"]), 1), else_=0)
            ).label("attended"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .join(CourseOffering, CourseOffering.id == Enrollment.offering_id)
        .join(Course, Course.id == CourseOffering.course_id)
        .outerjoin(Attendance, Attendance.enrollment_id == Enrollment.id)
        .filter(Enrollment.status == "enrolled")
        .group_by(Student.id, CourseOffering.id)
        .order_by(Course.code, Student.roll_number)
        .all()
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Roll Number", "Student Name", "Course", "Section", "Total Classes", "Attended", "Percentage", "Status"])
    for roll, fn, ln, code, sec, total, attended in rows:
        attended = attended or 0
        pct = round((attended / total) * 100.0, 2) if total > 0 else 100.0
        status_label = "SHORTAGE" if (total > 0 and pct < 75.0) else "OK"
        writer.writerow([roll, f"{fn} {ln}", code, sec, total, attended, pct, status_label])

    log_audit("EXPORT", "Attendance", None, f"Exported {len(rows)} attendance summary rows.", commit=True)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=campusdb_attendance.csv"},
    )
