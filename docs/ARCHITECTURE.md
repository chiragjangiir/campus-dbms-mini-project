# System Architecture (`ARCHITECTURE.md`)

CampusDB follows a modular **Application Factory + Blueprint** architecture in Flask.

## Request Lifecycle (Beginner Walkthrough)

1. **Browser Request:** A user submits a form or clicks a link (e.g., `GET /students/`).
2. **WSGI / Flask Routing:** `run.py` passes the request to the Flask app created by `create_app()` in `app/__init__.py`.
3. **Authentication & RBAC:** `@login_required` (Flask-Login) checks the signed session cookie; `@admin_required` or `@faculty_or_admin_required` checks `current_user.role_name`.
4. **CSRF Validation:** For `POST` requests, `Flask-WTF` validates the hidden `csrf_token` field.
5. **Service & ORM Layer:** Route handlers validate input, call helpers in `app/services/` (e.g., `compute_grade`, `detect_timetable_conflicts`, `log_audit`), and query SQLAlchemy models in `app/models/`.
6. **Database Transaction:** SQLAlchemy generates parameterized SQL (`SELECT`, `INSERT`, `UPDATE`) and executes it against SQLite or MySQL inside a transaction. On any `IntegrityError` or validation failure, `db.session.rollback()` restores consistency.
7. **Template Rendering:** Flask renders Jinja2 templates (`app/templates/`) inheriting from `base.html`, returning HTML or a `text/csv` download.

## Module Responsibilities

- `app/config.py`: Environment-driven configuration (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`) supporting SQLite and MySQL.
- `app/extensions.py`: Extension singletons and SQLite `PRAGMA foreign_keys=ON` listener.
- `app/models/`: 17 relational models split across `auth.py`, `academic.py`, `people.py`, and `operations.py`.
- `app/services/`: Cross-cutting business logic (`audit.py`, `grading.py`, `db_views.py`, `security.py`).
- Feature Blueprints: `auth`, `admin`, `students`, `faculty`, `courses`, `attendance`, `examinations`, `timetable`, `reports`.
