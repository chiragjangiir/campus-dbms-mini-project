"""Flask application factory for CampusDB."""

from __future__ import annotations

import os

from flask import Flask, render_template

from app.config import CONFIG_MAP
from app.extensions import csrf, db, login_manager, migrate


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the CampusDB Flask application."""
    flask_app = Flask(__name__, instance_relative_config=True)

    env_name = config_name or os.getenv("FLASK_ENV", "development")
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])
    flask_app.config.from_object(config_cls)

    # Initialize extensions
    db.init_app(flask_app)
    migrate.init_app(flask_app, db)
    login_manager.init_app(flask_app)
    csrf.init_app(flask_app)

    # Register models for Alembic / SQLAlchemy metadata
    import app.models  # noqa: F401

    # Register blueprints
    from app.admin.routes import admin_bp
    from app.attendance.routes import attendance_bp
    from app.auth.routes import auth_bp
    from app.courses.routes import courses_bp
    from app.examinations.routes import examinations_bp
    from app.faculty.routes import faculty_bp
    from app.reports.routes import reports_bp
    from app.students.routes import students_bp
    from app.timetable.routes import timetable_bp

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(admin_bp)
    flask_app.register_blueprint(students_bp)
    flask_app.register_blueprint(faculty_bp)
    flask_app.register_blueprint(courses_bp)
    flask_app.register_blueprint(attendance_bp)
    flask_app.register_blueprint(examinations_bp)
    flask_app.register_blueprint(timetable_bp)
    flask_app.register_blueprint(reports_bp)

    # Error handlers
    @flask_app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/403.html"), 403

    @flask_app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @flask_app.errorhandler(500)
    def server_error(_err):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    # Health check endpoint
    @flask_app.route("/health")
    def health():
        return {"status": "ok", "app": "CampusDB"}, 200

    return flask_app
