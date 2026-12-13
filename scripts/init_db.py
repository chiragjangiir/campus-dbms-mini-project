"""Initialize CampusDB database schema, default roles, and SQL views."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models.auth import Role  # noqa: E402
from app.services.db_views import sync_database_views  # noqa: E402

DEFAULT_ROLES = [
    ("admin", "System administrator with full institutional access"),
    ("faculty", "Teaching faculty with attendance, marks, and roster access"),
    ("student", "Student with read-only access to own records and timetable"),
]


def init_database() -> None:
    """Create all tables, seed roles, and create SQL views."""
    app = create_app()
    with app.app_context():
        db.create_all()
        for role_name, desc in DEFAULT_ROLES:
            if not Role.query.filter_by(name=role_name).first():
                db.session.add(Role(name=role_name, description=desc))
        db.session.commit()
        sync_database_views()
        print("CampusDB database schema, roles, and SQL views initialized successfully.")


if __name__ == "__main__":
    init_database()
