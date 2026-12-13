"""Tests for reports, CSV exports, SQL explorer, and transaction rollback."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Department
from tests.conftest import login_as


def test_reports_and_csv_exports(client):
    login_as(client, "admin")

    assert client.get("/reports/").status_code == 200
    assert client.get("/reports/sql-explorer").status_code == 200
    assert client.get("/reports/sql-explorer?demo=sql_view_enrollment").status_code == 200

    for csv_url in [
        "/students/export.csv",
        "/attendance/export.csv",
        "/reports/exam-results.csv",
    ]:
        resp = client.get(csv_url)
        assert resp.status_code == 200
        assert "text/csv" in resp.content_type


def test_sql_views_return_expected_columns(app):
    with app.app_context():
        rows = db.session.execute(text("SELECT course_code, enrolled_count FROM v_course_enrollment_stats")).fetchall()
        assert len(rows) >= 2


def test_transaction_rollback_preserves_consistency(app):
    with app.app_context():
        initial_count = Department.query.count()
        try:
            db.session.add(Department(code="IT", name="Information Tech", building="Block D"))
            # Duplicate code triggers IntegrityError on flush/commit
            db.session.add(Department(code="IT", name="Duplicate IT", building="Block D"))
            db.session.commit()
            pytest.fail("Expected IntegrityError was not raised")
        except IntegrityError:
            db.session.rollback()

        assert Department.query.count() == initial_count
