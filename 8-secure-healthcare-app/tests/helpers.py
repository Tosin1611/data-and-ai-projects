"""Shared set-up. The tests use a temporary SQLite file and mongomock, a pretend
MongoDB that lives in memory, so they never touch real records and need no server."""
import os
import tempfile
import unittest

import mongomock

from app import create_app
from db import mongo_records
from db.sqlite_auth import create_user


class AppTestCase(unittest.TestCase):
    extra_config = {}

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test_secret",
            "AUTH_DB_PATH": self.db_path,
            "SESSION_COOKIE_SECURE": False,
            "WTF_CSRF_ENABLED": False,        # switched back on in the CSRF tests
            "DEMO_MODE": False,
            **self.extra_config
        }, mongo_client=mongomock.MongoClient())

        mongo_records.seed_default_patient_records()       # one patient, P001 Alice Johnson
        create_user(self.db_path, "adminuser", "password123", "admin")
        create_user(self.db_path, "clinicianuser", "password123", "clinician")
        create_user(self.db_path, "patientuser", "password123", "patient", "P001")
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def login(self, username, password="password123"):
        return self.client.post("/login", data={"username": username, "password": password},
                                follow_redirects=True)
