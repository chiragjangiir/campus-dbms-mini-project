"""Authentication, authorization, and audit logging models."""

from __future__ import annotations

from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


def utcnow() -> datetime:
    """Return timezone-naive UTC timestamp for SQLite/MySQL compatibility."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role(db.Model):
    """System role for Role-Based Access Control (admin, faculty, student)."""

    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(32), unique=True, nullable=False, index=True)
    description = db.Column(db.String(200), nullable=False, default="")

    users = db.relationship("User", back_populates="role", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Role {self.name}>"


class User(UserMixin, db.Model):
    """Application user account with salted password hash and role binding."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role_id = db.Column(
        db.Integer,
        db.ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    last_login_at = db.Column(db.DateTime, nullable=True)

    role = db.relationship("Role", back_populates="users")
    student_profile = db.relationship(
        "Student",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    faculty_profile = db.relationship(
        "Faculty",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store password using Werkzeug PBKDF2/scrypt."""
        if not raw_password or len(raw_password) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Verify plaintext password against stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    @property
    def role_name(self) -> str:
        return self.role.name if self.role else ""

    @property
    def display_name(self) -> str:
        if self.student_profile:
            return self.student_profile.full_name
        if self.faculty_profile:
            return self.faculty_profile.full_name
        return self.username

    def has_role(self, *roles: str) -> bool:
        return self.role_name in roles

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.role_name})>"


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    """Flask-Login callback to reload user from session."""
    if not user_id or not user_id.isdigit():
        return None
    return db.session.get(User, int(user_id))


class AuditLog(db.Model):
    """Immutable audit trail for administrative and academic state changes."""

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    username = db.Column(db.String(64), nullable=False, default="system")
    action = db.Column(db.String(32), nullable=False, index=True)
    entity_type = db.Column(db.String(64), nullable=False, index=True)
    entity_id = db.Column(db.String(64), nullable=True)
    details = db.Column(db.Text, nullable=False, default="")
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    actor = db.relationship("User", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} {self.entity_type}:{self.entity_id}>"
