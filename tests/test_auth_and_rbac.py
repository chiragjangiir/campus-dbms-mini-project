"""Tests for startup, authentication, role-based access control, and user status."""

from __future__ import annotations

from app.extensions import db
from app.models import User
from tests.conftest import login_as


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_unauthenticated_redirect(client):
    resp = client.get("/")
    assert resp.status_code == 302
    assert "/auth/login" in resp.location


def test_invalid_login_rejected(client):
    resp = client.post(
        "/auth/login",
        data={"identifier": "admin", "password": "WrongPassword1"},
    )
    assert resp.status_code == 401
    assert b"Invalid username/email or password" in resp.data


def test_deactivated_user_cannot_login(app, client):
    with app.app_context():
        user = User.query.filter_by(username="stu1").first()
        user.is_active = False
        db.session.commit()

    resp = client.post(
        "/auth/login",
        data={"identifier": "stu1", "password": "TestPass123"},
    )
    assert resp.status_code == 403


def test_rbac_student_blocked_from_admin_routes(client):
    login_as(client, "stu1")
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/audit-logs").status_code == 403
    assert client.get("/students/new").status_code == 403
    assert client.get("/reports/").status_code == 403


def test_rbac_faculty_allowed_academics_blocked_admin(client):
    login_as(client, "fac1")
    assert client.get("/students/").status_code == 200
    assert client.get("/attendance/mark").status_code == 200
    assert client.get("/reports/").status_code == 200
    assert client.get("/admin/users").status_code == 403


def test_admin_can_access_all_and_logout(client):
    resp = login_as(client, "admin")
    assert resp.status_code == 200
    assert b"Academic Registry Dashboard" in resp.data

    assert client.get("/admin/users").status_code == 200
    assert client.get("/admin/audit-logs").status_code == 200

    out = client.post("/auth/logout", follow_redirects=True)
    assert out.status_code == 200
    assert b"Sign In to CampusDB" in out.data
