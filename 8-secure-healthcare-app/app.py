import logging
import os

from flask import Flask, render_template
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config
from db.mongo_records import init_mongo_records
from db.sqlite_auth import init_auth_db, seed_default_users
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.clinician_routes import clinician_bp
from routes.patient_routes import patient_bp

csrf = CSRFProtect()


def configure_logging(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )
    # Leave page-by-page web server lines (and the debugger PIN) out of the audit log
    logging.getLogger("werkzeug").setLevel(logging.WARNING)


def create_app(test_config=None, mongo_client=None):
    """Build the app. Tests pass their own settings and a fake Mongo client."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if not app.config["TESTING"]:
        configure_logging(app.config["LOG_FILE"])

    if not app.config["SECRET_KEY"]:
        # Safe fallback: nobody can guess it, but everyone is logged out when the app restarts
        app.config["SECRET_KEY"] = os.urandom(32)
        logging.warning("SECRET_KEY is not set. Using a temporary random key.")

    # Every POST form must carry a hidden token, so other websites cannot submit forms for a user
    csrf.init_app(app)

    init_auth_db(app.config["AUTH_DB_PATH"])
    init_mongo_records(
        app.config["MONGO_URI"],
        app.config["MONGO_DB_NAME"],
        app.config["MONGO_COLLECTION"],
        client=mongo_client,
        seed_demo=app.config["DEMO_MODE"]
    )
    if app.config["DEMO_MODE"]:
        seed_default_users(app.config["AUTH_DB_PATH"])

    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(clinician_bp)
    app.register_blueprint(admin_bp)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Frame-Options"] = "DENY"                 # no hidden framing by other sites
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"               # records are not kept by the browser
        return response

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", message="You are not authorised to access this page."), 403

    @app.errorhandler(CSRFError)
    def bad_token(_error):
        return render_template("error.html", message="This form has expired. Please go back and try again."), 400

    return app


if __name__ == "__main__":
    create_app().run(debug=Config.DEBUG_MODE)
