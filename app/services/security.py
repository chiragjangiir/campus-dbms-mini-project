"""Role-Based Access Control (RBAC) decorators and password policy helpers."""

from __future__ import annotations

from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def role_required(*allowed_roles: str):
    """Restrict route access to authenticated users holding one of allowed_roles."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped_view(*args, **kwargs):
            if not current_user.is_active:
                abort(403)
            if current_user.role_name not in allowed_roles:
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator


def admin_required(view_func):
    """Allow only admin users."""
    return role_required("admin")(view_func)


def faculty_or_admin_required(view_func):
    """Allow faculty and admin users."""
    return role_required("admin", "faculty")(view_func)


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password complexity for account creation and password updates."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(ch.isalpha() for ch in password):
        return False, "Password must contain at least one letter."
    if not any(ch.isdigit() for ch in password):
        return False, "Password must contain at least one number."
    return True, ""
