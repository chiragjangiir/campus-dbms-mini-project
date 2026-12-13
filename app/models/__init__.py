"""Export all SQLAlchemy models for application and Alembic discovery."""

from app.models.academic import (
    Classroom,
    Course,
    CourseOffering,
    Department,
    Program,
    Semester,
)
from app.models.auth import AuditLog, Role, User
from app.models.operations import (
    Assessment,
    Attendance,
    Enrollment,
    Examination,
    Marks,
    Timetable,
)
from app.models.people import Faculty, Student

__all__ = [
    "Role",
    "User",
    "AuditLog",
    "Department",
    "Program",
    "Semester",
    "Course",
    "CourseOffering",
    "Classroom",
    "Student",
    "Faculty",
    "Enrollment",
    "Attendance",
    "Examination",
    "Assessment",
    "Marks",
    "Timetable",
]
