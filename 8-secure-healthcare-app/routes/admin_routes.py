import logging
import sqlite3
from flask import Blueprint, current_app, render_template, request, flash, redirect, url_for, session
from auth_helpers import login_required, role_required
from db.sqlite_auth import get_all_users, create_user, toggle_user_active, get_user_by_username
from db.mongo_records import get_patient_record
from validators import validate_username, validate_password, validate_role, validate_patient_id

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard", methods=["GET", "POST"])
@login_required
@role_required("admin")
def dashboard():
    db_path = current_app.config["AUTH_DB_PATH"]

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "").strip()
        linked_patient_id = request.form.get("linked_patient_id", "").strip()

        valid_username, message = validate_username(username)
        if not valid_username:
            flash(message)
            users = get_all_users(db_path)
            return render_template("admin_dashboard.html", users=users)

        valid_password, message = validate_password(password)
        if not valid_password:
            flash(message)
            users = get_all_users(db_path)
            return render_template("admin_dashboard.html", users=users)

        valid_role_value, message = validate_role(role)
        if not valid_role_value:
            flash(message)
            users = get_all_users(db_path)
            return render_template("admin_dashboard.html", users=users)

        if role == "patient":
            valid_patient, message = validate_patient_id(linked_patient_id)
            if not valid_patient:
                flash("Patient accounts require a valid linked patient ID.")
                users = get_all_users(db_path)
                return render_template("admin_dashboard.html", users=users)
            if get_patient_record(linked_patient_id) is None:
                flash("No patient record exists with that ID. A clinician must create it first.")
                users = get_all_users(db_path)
                return render_template("admin_dashboard.html", users=users)
        else:
            linked_patient_id = None

        existing_user = get_user_by_username(db_path, username)
        if existing_user:
            flash("Username already exists.")
            users = get_all_users(db_path)
            return render_template("admin_dashboard.html", users=users)

        try:
            create_user(db_path, username, password, role, linked_patient_id)
        except sqlite3.IntegrityError:      # someone else took the name a moment ago
            flash("Username already exists.")
            return redirect(url_for("admin.dashboard"))
        logging.info(
            "Admin %s created user %s with role %s",
            session.get("username"),
            username,
            role
        )
        flash("User created successfully.", "success")
        return redirect(url_for("admin.dashboard"))

    users = get_all_users(db_path)
    return render_template("admin_dashboard.html", users=users)


@admin_bp.route("/toggle_user/<int:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def toggle_user(user_id):
    if user_id == session["user_id"]:
        flash("You cannot deactivate your own account.")
        return redirect(url_for("admin.dashboard"))
    toggle_user_active(current_app.config["AUTH_DB_PATH"], user_id)
    logging.info("Admin %s toggled user active status for user id %s", session.get("username"), user_id)
    flash("User account status updated.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/audit_log")
@login_required
@role_required("admin")
def audit_log():
    """Show the most recent 200 log lines, newest first."""
    try:
        with open(current_app.config["LOG_FILE"], encoding="utf-8", errors="replace") as log_file:
            lines = log_file.read().splitlines()[-200:][::-1]
    except FileNotFoundError:
        lines = []
    logging.info("Admin %s viewed the audit log", session.get("username"))
    return render_template("audit_log.html", lines=lines)
