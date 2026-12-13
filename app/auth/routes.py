"""Authentication and profile routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models.auth import User, utcnow
from app.services.audit import log_audit
from app.services.security import validate_password_strength

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate user with username or email and password."""
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

        if not user or not user.check_password(password):
            flash("Invalid username/email or password.", "danger")
            return render_template("auth/login.html"), 401

        if not user.is_active:
            flash("Your account has been deactivated. Contact the administrator.", "warning")
            return render_template("auth/login.html"), 403

        login_user(user, remember=remember)
        user.last_login_at = utcnow()
        log_audit("LOGIN", "User", user.id, f"User {user.username} signed in.")
        db.session.commit()

        next_url = request.args.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Sign out current user and record audit event."""
    log_audit("LOGOUT", "User", current_user.id, f"User {current_user.username} signed out.")
    db.session.commit()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View own profile and update password."""
    if request.method == "POST":
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")

        if not current_user.check_password(current_pw):
            flash("Current password is incorrect.", "danger")
            return render_template("auth/profile.html"), 400

        if new_pw != confirm_pw:
            flash("New passwords do not match.", "danger")
            return render_template("auth/profile.html"), 400

        ok, msg = validate_password_strength(new_pw)
        if not ok:
            flash(msg, "danger")
            return render_template("auth/profile.html"), 400

        current_user.set_password(new_pw)
        log_audit("UPDATE", "User", current_user.id, "Password updated by user.")
        db.session.commit()
        flash("Password updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html")
