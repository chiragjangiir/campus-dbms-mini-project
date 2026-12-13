"""Operational academic models: Enrollment, Attendance, Examination, Assessment, Marks, Timetable."""

from __future__ import annotations

from app.extensions import db
from app.models.auth import utcnow


class Enrollment(db.Model):
    """Associative entity linking a Student to a CourseOffering."""

    __tablename__ = "enrollments"
    __table_args__ = (
        db.UniqueConstraint("student_id", "offering_id", name="uq_enrollment_student_offering"),
        db.CheckConstraint("status IN ('enrolled', 'dropped', 'completed')", name="ck_enrollment_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    offering_id = db.Column(
        db.Integer,
        db.ForeignKey("course_offerings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    enrolled_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    status = db.Column(db.String(16), nullable=False, default="enrolled", index=True)

    student = db.relationship("Student", back_populates="enrollments")
    offering = db.relationship("CourseOffering", back_populates="enrollments")
    attendance_records = db.relationship(
        "Attendance",
        back_populates="enrollment",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Enrollment s={self.student_id} o={self.offering_id}>"


class Attendance(db.Model):
    """Daily class attendance record per enrollment and date."""

    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("enrollment_id", "attendance_date", name="uq_attendance_enrollment_date"),
        db.CheckConstraint("status IN ('present', 'absent', 'late', 'excused')", name="ck_attendance_status"),
        db.Index("ix_attendance_date_status", "attendance_date", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    enrollment_id = db.Column(
        db.Integer,
        db.ForeignKey("enrollments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attendance_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(16), nullable=False, default="present")
    marked_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    remarks = db.Column(db.String(200), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    enrollment = db.relationship("Enrollment", back_populates="attendance_records")
    marked_by = db.relationship("User", foreign_keys=[marked_by_id])

    def __repr__(self) -> str:
        return f"<Attendance e={self.enrollment_id} {self.attendance_date} {self.status}>"


class Examination(db.Model):
    """Examination cycle in a semester (e.g., Mid-Term Fall 2026)."""

    __tablename__ = "examinations"
    __table_args__ = (
        db.UniqueConstraint("name", "semester_id", name="uq_exam_name_semester"),
        db.CheckConstraint(
            "exam_type IN ('mid_term', 'end_term', 'quiz', 'practical', 'assignment')",
            name="ck_exam_type",
        ),
        db.CheckConstraint("end_date >= start_date", name="ck_exam_dates"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    exam_type = db.Column(db.String(24), nullable=False, default="mid_term")
    semester_id = db.Column(
        db.Integer,
        db.ForeignKey("semesters.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_published = db.Column(db.Boolean, nullable=False, default=False)

    semester = db.relationship("Semester", back_populates="examinations")
    assessments = db.relationship(
        "Assessment",
        back_populates="examination",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Examination {self.name}>"


class Assessment(db.Model):
    """Specific exam paper / assessment component for a course offering."""

    __tablename__ = "assessments"
    __table_args__ = (
        db.UniqueConstraint("examination_id", "offering_id", "title", name="uq_assessment_exam_off_title"),
        db.CheckConstraint("max_marks > 0", name="ck_assessment_max_marks"),
        db.CheckConstraint(
            "passing_marks >= 0 AND passing_marks <= max_marks",
            name="ck_assessment_passing_marks",
        ),
        db.CheckConstraint(
            "weightage_percent > 0 AND weightage_percent <= 100",
            name="ck_assessment_weightage",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examinations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    offering_id = db.Column(
        db.Integer,
        db.ForeignKey("course_offerings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(120), nullable=False)
    max_marks = db.Column(db.Float, nullable=False, default=100.0)
    passing_marks = db.Column(db.Float, nullable=False, default=40.0)
    weightage_percent = db.Column(db.Float, nullable=False, default=100.0)
    exam_date = db.Column(db.Date, nullable=True)

    examination = db.relationship("Examination", back_populates="assessments")
    offering = db.relationship("CourseOffering", back_populates="assessments")
    marks = db.relationship("Marks", back_populates="assessment", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Assessment {self.title}>"


class Marks(db.Model):
    """Student marks for an assessment with computed letter grade."""

    __tablename__ = "marks"
    __table_args__ = (
        db.UniqueConstraint("assessment_id", "student_id", name="uq_marks_assessment_student"),
        db.CheckConstraint("marks_obtained >= 0", name="ck_marks_non_negative"),
    )

    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(
        db.Integer,
        db.ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    marks_obtained = db.Column(db.Float, nullable=False)
    grade = db.Column(db.String(4), nullable=False, default="F")
    remarks = db.Column(db.String(200), nullable=False, default="")
    entered_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    assessment = db.relationship("Assessment", back_populates="marks")
    student = db.relationship("Student", back_populates="marks_records")
    entered_by = db.relationship("User", foreign_keys=[entered_by_id])

    def __repr__(self) -> str:
        return f"<Marks a={self.assessment_id} s={self.student_id} {self.marks_obtained}>"


class Timetable(db.Model):
    """Scheduled class slot linking a CourseOffering and Classroom."""

    __tablename__ = "timetables"
    __table_args__ = (
        db.CheckConstraint("day_of_week >= 1 AND day_of_week <= 6", name="ck_timetable_day"),
        db.CheckConstraint("end_time > start_time", name="ck_timetable_time_order"),
        db.UniqueConstraint("classroom_id", "day_of_week", "start_time", name="uq_timetable_room_slot"),
        db.Index("ix_timetable_day_time", "day_of_week", "start_time", "end_time"),
    )

    id = db.Column(db.Integer, primary_key=True)
    offering_id = db.Column(
        db.Integer,
        db.ForeignKey("course_offerings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    classroom_id = db.Column(
        db.Integer,
        db.ForeignKey("classrooms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    day_of_week = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)

    offering = db.relationship("CourseOffering", back_populates="timetable_slots")
    classroom = db.relationship("Classroom", back_populates="timetable_slots")

    DAY_NAMES = {
        1: "Monday",
        2: "Tuesday",
        3: "Wednesday",
        4: "Thursday",
        5: "Friday",
        6: "Saturday",
    }

    @property
    def day_name(self) -> str:
        return self.DAY_NAMES.get(self.day_of_week, "Unknown")

    def __repr__(self) -> str:
        return f"<Timetable {self.day_name} {self.start_time}-{self.end_time}>"
