"""Core academic structure models: Department, Program, Semester, Course, CourseOffering, Classroom."""

from __future__ import annotations

from app.extensions import db
from app.models.auth import utcnow


class Department(db.Model):
    """Academic department (e.g., CSE, ECE, ME)."""

    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(16), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    building = db.Column(db.String(80), nullable=False, default="Main Academic Block")
    hod_faculty_id = db.Column(
        db.Integer,
        db.ForeignKey("faculty.id", ondelete="SET NULL", use_alter=True, name="fk_dept_hod_faculty"),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    programs = db.relationship("Program", back_populates="department", cascade="all, delete-orphan")
    students = db.relationship("Student", back_populates="department")
    faculty_members = db.relationship(
        "Faculty",
        back_populates="department",
        foreign_keys="Faculty.department_id",
    )
    hod = db.relationship("Faculty", foreign_keys=[hod_faculty_id], post_update=True)
    courses = db.relationship("Course", back_populates="department")

    def __repr__(self) -> str:
        return f"<Department {self.code}>"


class Program(db.Model):
    """Degree program offered by a department (e.g., B.Tech CSE)."""

    __tablename__ = "programs"
    __table_args__ = (
        db.CheckConstraint("duration_years >= 1 AND duration_years <= 6", name="ck_program_duration"),
        db.CheckConstraint("total_credits > 0", name="ck_program_credits"),
    )

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    duration_years = db.Column(db.Integer, nullable=False, default=4)
    total_credits = db.Column(db.Integer, nullable=False, default=160)

    department = db.relationship("Department", back_populates="programs")
    students = db.relationship("Student", back_populates="program")

    def __repr__(self) -> str:
        return f"<Program {self.code}>"


class Semester(db.Model):
    """Academic term / semester."""

    __tablename__ = "semesters"
    __table_args__ = (
        db.CheckConstraint("term_number >= 1 AND term_number <= 12", name="ck_semester_term"),
        db.CheckConstraint("end_date > start_date", name="ck_semester_dates"),
    )

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    academic_year = db.Column(db.String(16), nullable=False)
    term_number = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_current = db.Column(db.Boolean, nullable=False, default=False, index=True)

    offerings = db.relationship("CourseOffering", back_populates="semester")
    examinations = db.relationship("Examination", back_populates="semester")

    def __repr__(self) -> str:
        return f"<Semester {self.code}>"


class Course(db.Model):
    """Catalog course definition."""

    __tablename__ = "courses"
    __table_args__ = (
        db.CheckConstraint("credits >= 1 AND credits <= 10", name="ck_course_credits"),
        db.CheckConstraint("semester_level >= 1 AND semester_level <= 12", name="ck_course_sem_level"),
        db.CheckConstraint("course_type IN ('core', 'elective', 'lab')", name="ck_course_type"),
    )

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(140), nullable=False)
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    credits = db.Column(db.Integer, nullable=False, default=4)
    semester_level = db.Column(db.Integer, nullable=False, default=1)
    course_type = db.Column(db.String(16), nullable=False, default="core")
    description = db.Column(db.Text, nullable=False, default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    department = db.relationship("Department", back_populates="courses")
    offerings = db.relationship("CourseOffering", back_populates="course", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Course {self.code}>"


class CourseOffering(db.Model):
    """Concrete offering of a course in a semester taught by a faculty member."""

    __tablename__ = "course_offerings"
    __table_args__ = (
        db.UniqueConstraint("course_id", "semester_id", "section", name="uq_offering_course_sem_sec"),
        db.CheckConstraint("max_capacity > 0", name="ck_offering_capacity"),
    )

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    semester_id = db.Column(
        db.Integer,
        db.ForeignKey("semesters.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    faculty_id = db.Column(
        db.Integer,
        db.ForeignKey("faculty.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    section = db.Column(db.String(8), nullable=False, default="A")
    max_capacity = db.Column(db.Integer, nullable=False, default=60)

    course = db.relationship("Course", back_populates="offerings")
    semester = db.relationship("Semester", back_populates="offerings")
    faculty = db.relationship("Faculty", back_populates="offerings")
    enrollments = db.relationship("Enrollment", back_populates="offering", cascade="all, delete-orphan")
    assessments = db.relationship("Assessment", back_populates="offering", cascade="all, delete-orphan")
    timetable_slots = db.relationship("Timetable", back_populates="offering", cascade="all, delete-orphan")

    @property
    def label(self) -> str:
        return f"{self.course.code} ({self.section}) - {self.semester.code}"

    def __repr__(self) -> str:
        return f"<CourseOffering {self.course_id}/{self.semester_id}/{self.section}>"


class Classroom(db.Model):
    """Physical classroom or laboratory room."""

    __tablename__ = "classrooms"
    __table_args__ = (
        db.CheckConstraint("capacity > 0", name="ck_classroom_capacity"),
        db.CheckConstraint("room_type IN ('lecture', 'lab', 'seminar')", name="ck_classroom_type"),
    )

    id = db.Column(db.Integer, primary_key=True)
    room_code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    building = db.Column(db.String(80), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=60)
    room_type = db.Column(db.String(16), nullable=False, default="lecture")

    timetable_slots = db.relationship("Timetable", back_populates="classroom")

    def __repr__(self) -> str:
        return f"<Classroom {self.room_code}>"
