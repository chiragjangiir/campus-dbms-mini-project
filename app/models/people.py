"""Student and Faculty profile models."""

from __future__ import annotations

from app.extensions import db
from app.models.auth import utcnow


class Student(db.Model):
    """Student academic profile linked 1-to-1 with a User account."""

    __tablename__ = "students"
    __table_args__ = (
        db.CheckConstraint("current_semester >= 1 AND current_semester <= 12", name="ck_student_semester"),
        db.CheckConstraint("admission_year >= 2000 AND admission_year <= 2100", name="ck_student_adm_year"),
        db.CheckConstraint(
            "status IN ('active', 'graduated', 'suspended', 'inactive')",
            name="ck_student_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    roll_number = db.Column(db.String(24), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False, default="")
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    program_id = db.Column(
        db.Integer,
        db.ForeignKey("programs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    current_semester = db.Column(db.Integer, nullable=False, default=1)
    admission_year = db.Column(db.Integer, nullable=False, default=2024)
    status = db.Column(db.String(16), nullable=False, default="active", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="student_profile")
    department = db.relationship("Department", back_populates="students")
    program = db.relationship("Program", back_populates="students")
    enrollments = db.relationship("Enrollment", back_populates="student", cascade="all, delete-orphan")
    marks_records = db.relationship("Marks", back_populates="student", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self) -> str:
        return f"<Student {self.roll_number}>"


class Faculty(db.Model):
    """Faculty profile linked 1-to-1 with a User account."""

    __tablename__ = "faculty"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    employee_code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False, default="")
    designation = db.Column(db.String(64), nullable=False, default="Assistant Professor")
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    joining_date = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="faculty_profile")
    department = db.relationship(
        "Department",
        back_populates="faculty_members",
        foreign_keys=[department_id],
    )
    offerings = db.relationship("CourseOffering", back_populates="faculty")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __repr__(self) -> str:
        return f"<Faculty {self.employee_code}>"
