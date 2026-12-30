import logging
from functools import wraps

from flask import abort, current_app, flash, redirect, request, session, url_for

from db.sqlite_auth import get_user_by_id


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("auth.login"))

        # Check the account again on every request, so deactivating a user or changing
        # their role takes effect at once and not only when their session ends
        user = get_user_by_id(current_app.config["AUTH_DB_PATH"], session["user_id"])
        if user is None or user["active"] != 1:
            logging.warning("Blocked session for inactive or deleted user id %s", session["user_id"])
            session.clear()
            flash("Please log in first.")
            return redirect(url_for("auth.login"))
        session["role"] = user["role"]
        session["linked_patient_id"] = user["linked_patient_id"]
        return view_func(*args, **kwargs)
    return wrapped_view


def role_required(required_role):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if session.get("role") != required_role:
                logging.warning(
                    "Access denied: user %s (role %s) tried %s",
                    session.get("username"), session.get("role"), request.endpoint
                )
                abort(403)
            return view_func(*args, **kwargs)
        return wrapped_view
    return decorator
