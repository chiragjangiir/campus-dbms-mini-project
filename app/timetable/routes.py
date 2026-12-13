"""Timetable scheduling routes with classroom and faculty conflict detection."""

from __future__ import annotations

from datetime import time

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.academic import Classroom, CourseOffering
from app.models.operations import Enrollment, Timetable
from app.models.people import Faculty
from app.services.audit import log_audit
from app.services.security import admin_required

timetable_bp = Blueprint("timetable", __name__, url_prefix="/timetable")


def detect_timetable_conflicts(
    offering: CourseOffering,
    classroom_id: int,
    day_of_week: int,
    start_time: time,
    end_time: time,
) -> list[str]:
    """Check for overlapping classroom, faculty, or offering schedule conflicts."""
    conflicts: list[str] = []

    overlapping_slots = Timetable.query.filter(
        Timetable.day_of_week == day_of_week,
        Timetable.start_time < end_time,
        Timetable.end_time > start_time,
    ).all()

    for slot in overlapping_slots:
        if slot.classroom_id == classroom_id:
            conflicts.append(
                f"Classroom {slot.classroom.room_code} is already booked by "
                f"{slot.offering.course.code} ({slot.start_time.strftime('%H:%M')}-{slot.end_time.strftime('%H:%M')})."
            )
        if slot.offering.faculty_id == offering.faculty_id:
            conflicts.append(
                f"Faculty {offering.faculty.full_name} is already scheduled for "
                f"{slot.offering.course.code} ({slot.start_time.strftime('%H:%M')}-{slot.end_time.strftime('%H:%M')})."
            )
        if slot.offering_id == offering.id:
            conflicts.append(
                f"Offering {offering.course.code} ({offering.section}) already has an overlapping slot."
            )

    return conflicts


@timetable_bp.route("/")
@login_required
def index():
    """Display weekly timetable filtered by role or selected faculty/classroom."""
    day_filter = request.args.get("day", type=int)
    faculty_filter = request.args.get("faculty_id", type=int)

    query = Timetable.query.join(CourseOffering).join(Classroom)

    if current_user.has_role("student") and current_user.student_profile:
        enrolled_offering_ids = [
            e.offering_id
            for e in Enrollment.query.filter_by(
                student_id=current_user.student_profile.id,
                status="enrolled",
            ).all()
        ]
        query = query.filter(
            Timetable.offering_id.in_(enrolled_offering_ids) if enrolled_offering_ids else False
        )
    elif current_user.has_role("faculty") and current_user.faculty_profile and not faculty_filter:
        faculty_filter = current_user.faculty_profile.id

    if day_filter:
        query = query.filter(Timetable.day_of_week == day_filter)
    if faculty_filter:
        query = query.filter(CourseOffering.faculty_id == faculty_filter)

    slots = query.order_by(Timetable.day_of_week.asc(), Timetable.start_time.asc()).all()
    offerings = CourseOffering.query.all()
    classrooms = Classroom.query.order_by(Classroom.room_code.asc()).all()
    faculty_list = Faculty.query.filter_by(is_active=True).order_by(Faculty.first_name).all()

    return render_template(
        "timetable/index.html",
        slots=slots,
        offerings=offerings,
        classrooms=classrooms,
        faculty_list=faculty_list,
        day_names=Timetable.DAY_NAMES,
        day_filter=day_filter,
        faculty_filter=faculty_filter,
    )


@timetable_bp.route("/create", methods=["POST"])
@admin_required
def create_slot():
    """Create a timetable slot after checking classroom and faculty conflicts."""
    offering_id = request.form.get("offering_id", type=int)
    classroom_id = request.form.get("classroom_id", type=int)
    day_of_week = request.form.get("day_of_week", type=int)
    start_raw = request.form.get("start_time", "")
    end_raw = request.form.get("end_time", "")

    try:
        if not all([offering_id, classroom_id, day_of_week, start_raw, end_raw]):
            raise ValueError("All timetable fields are required.")
        start_t = time.fromisoformat(start_raw)
        end_t = time.fromisoformat(end_raw)
        if end_t <= start_t:
            raise ValueError("End time must be after start time.")
        if day_of_week < 1 or day_of_week > 6:
            raise ValueError("Day of week must be Monday (1) through Saturday (6).")

        offering = db.get_or_404(CourseOffering, offering_id)
        conflicts = detect_timetable_conflicts(offering, classroom_id, day_of_week, start_t, end_t)
        if conflicts:
            for c in conflicts:
                flash(f"Schedule Conflict: {c}", "danger")
            return redirect(url_for("timetable.index"))

        slot = Timetable(
            offering_id=offering_id,
            classroom_id=classroom_id,
            day_of_week=day_of_week,
            start_time=start_t,
            end_time=end_t,
        )
        db.session.add(slot)
        db.session.flush()
        log_audit(
            "CREATE",
            "Timetable",
            slot.id,
            f"Scheduled {offering.course.code} on {slot.day_name} {start_raw}-{end_raw}.",
        )
        db.session.commit()
        flash("Timetable slot scheduled.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Could not schedule slot: {exc}", "danger")
    return redirect(url_for("timetable.index"))


@timetable_bp.route("/<int:slot_id>/delete", methods=["POST"])
@admin_required
def delete_slot(slot_id: int):
    """Remove a scheduled timetable slot."""
    slot = db.get_or_404(Timetable, slot_id)
    log_audit("DELETE", "Timetable", slot.id, f"Removed timetable slot {slot.id}.")
    db.session.delete(slot)
    db.session.commit()
    flash("Timetable slot removed.", "info")
    return redirect(url_for("timetable.index"))
