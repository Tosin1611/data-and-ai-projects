import os
from datetime import timedelta


def env_flag(name):
    return os.environ.get(name, "0") == "1"


class Config:
    # Secrets come from the environment and are never written in the code
    SECRET_KEY = os.environ.get("SECRET_KEY")
    AUTH_DB_PATH = os.environ.get("AUTH_DB_PATH", "auth.db")
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "secure_healthcare")
    MONGO_COLLECTION = os.environ.get("MONGO_COLLECTION", "patient_records")
    LOG_FILE = os.environ.get("LOG_FILE", "app.log")

    # Both are OFF unless you turn them on for local practice (see README)
    DEMO_MODE = env_flag("DEMO_MODE")          # creates the demo accounts and one demo patient
    DEBUG_MODE = env_flag("DEBUG_MODE")        # Flask's debugger lets a visitor run code: never use it live

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = not env_flag("LOCAL_HTTP")   # only send the cookie over HTTPS
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=20)

    # Lock a username after this many failures inside the window
    MAX_FAILED_LOGINS = 5
    LOCKOUT_MINUTES = 15
