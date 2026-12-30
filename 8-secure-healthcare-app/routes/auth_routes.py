import logging
from flask import Blueprint, current_app, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash
from db.sqlite_auth import (
    clear_failed_logins, count_recent_failures, get_user_by_username, record_failed_login
)
from validators import validate_username

auth_bp = Blueprint("auth", __name__)

# Checked when the username does not exist, so both cases take the same time
DUMMY_HASH = generate_password_hash("not-a-real-password")
LOGIN_FAILED = "Invalid username or password."


@auth_bp.route("/")
def index():
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db_path = current_app.config["AUTH_DB_PATH"]

        # Every failure shows the same message, so an attacker cannot learn which part was wrong
        valid_username, _ = validate_username(username)
        if not valid_username:
            flash(LOGIN_FAILED)
            logging.warning("Failed login: badly formed username.")
            return render_template("login.html")

        failures = count_recent_failures(db_path, username, current_app.config["LOCKOUT_MINUTES"])
        if failures >= current_app.config["MAX_FAILED_LOGINS"]:
            flash("Too many failed attempts. Please try again later.")
            logging.warning("Login blocked, too many failures for username: %s", username)
            return render_template("login.html"), 429

        user = get_user_by_username(db_path, username)
        password_ok = check_password_hash(user["password_hash"] if user else DUMMY_HASH, password)

        if user is None or not password_ok or user["active"] != 1:
            record_failed_login(db_path, username)
            flash(LOGIN_FAILED)
            logging.warning("Failed login attempt for username: %s", username)
            return render_template("login.html")

        clear_failed_logins(db_path, username)
        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["linked_patient_id"] = user["linked_patient_id"]

        logging.info("Successful login for username: %s with role: %s", username, user["role"])

        if user["role"] == "patient":
            return redirect(url_for("patient.dashboard"))
        if user["role"] == "clinician":
            return redirect(url_for("clinician.dashboard"))
        if user["role"] == "admin":
            return redirect(url_for("admin.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    username = session.get("username", "unknown")
    session.clear()
    logging.info("User logged out: %s", username)
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
