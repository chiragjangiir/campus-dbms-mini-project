"""Audit logging service for non-sensitive administrative and academic actions."""

from __future__ import annotations

from flask import has_request_context, request
from flask_login import current_user

from app.extensions import db
from app.models.auth import AuditLog


def log_audit(
    action: str,
    entity_type: str,
    entity_id: str | int | None = None,
    details: str = "",
    *,
    commit: bool = False,
) -> AuditLog:
    """Create an AuditLog entry without recording sensitive secrets or passwords."""
    user_id = None
    username = "system"
    ip_address = None

    if has_request_context():
        ip_address = request.remote_addr
        if current_user and getattr(current_user, "is_authenticated", False):
            user_id = current_user.id
            username = current_user.username

    entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action.upper()[:32],
        entity_type=entity_type[:64],
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details[:1000],
        ip_address=ip_address,
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry
