import tempfile
import unittest

from db.mongo_records import create_patient_record
from db.sqlite_auth import get_user_by_username
from tests.helpers import AppTestCase


class TestAdminRoutes(AppTestCase):
    def login_as_admin(self):
        return self.login("adminuser")

    def login_as_patient(self):
        return self.login("patientuser")

    def test_admin_dashboard_requires_login(self):
        response = self.client.get("/admin/dashboard", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please log in first.", response.data)

    def test_patient_cannot_access_admin_dashboard(self):
        self.login_as_patient()
        response = self.client.get("/admin/dashboard", follow_redirects=True)
        self.assertEqual(response.status_code, 403)
        self.assertIn(b"You are not authorised to access this page.", response.data)

    def test_admin_can_access_dashboard(self):
        self.login_as_admin()
        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin Dashboard", response.data)

    def test_admin_can_create_clinician_user(self):
        self.login_as_admin()

        response = self.client.post("/admin/dashboard", data={
            "username": "newclinician",
            "password": "newpass123",
            "role": "clinician",
            "linked_patient_id": ""
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"User created successfully.", response.data)

        created_user = get_user_by_username(self.db_path, "newclinician")
        self.assertIsNotNone(created_user)
        self.assertEqual(created_user["role"], "clinician")

    def test_patient_user_needs_an_existing_record(self):
        self.login_as_admin()
        response = self.client.post("/admin/dashboard", data={
            "username": "newpatient", "password": "newpass123", "role": "patient", "linked_patient_id": "P999"
        })
        self.assertIn(b"No patient record exists with that ID.", response.data)
        self.assertIsNone(get_user_by_username(self.db_path, "newpatient"))

    def test_audit_log_shows_lines_safely(self):
        self.login_as_admin()
        with tempfile.NamedTemporaryFile("w", suffix=".log") as log_file:
            log_file.write("first line\n<script>last line\n")
            log_file.flush()
            self.app.config["LOG_FILE"] = log_file.name
            page = self.client.get("/admin/audit_log").text
        self.assertIn("&lt;script&gt;last line", page)
        self.assertLess(page.index("last line"), page.index("first line"))

    def test_admin_can_create_patient_user_with_linked_patient_id(self):
        self.login_as_admin()
        create_patient_record({"patient_id": "P010", "full_name": "Chloe Webb"})

        response = self.client.post("/admin/dashboard", data={
            "username": "newpatient",
            "password": "newpass123",
            "role": "patient",
            "linked_patient_id": "P010"
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"User created successfully.", response.data)

        created_user = get_user_by_username(self.db_path, "newpatient")
        self.assertIsNotNone(created_user)
        self.assertEqual(created_user["role"], "patient")
        self.assertEqual(created_user["linked_patient_id"], "P010")

    def test_patient_user_creation_requires_linked_patient_id(self):
        self.login_as_admin()

        response = self.client.post("/admin/dashboard", data={
            "username": "badpatient",
            "password": "newpass123",
            "role": "patient",
            "linked_patient_id": ""
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Patient accounts require a valid linked patient ID.", response.data)

        created_user = get_user_by_username(self.db_path, "badpatient")
        self.assertIsNone(created_user)

    def test_duplicate_username_is_rejected(self):
        self.login_as_admin()

        response = self.client.post("/admin/dashboard", data={
            "username": "patientuser",
            "password": "newpass123",
            "role": "patient",
            "linked_patient_id": "P001"
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Username already exists.", response.data)

    def test_admin_can_toggle_user_status(self):
        self.login_as_admin()

        user_before = get_user_by_username(self.db_path, "patientuser")
        self.assertEqual(user_before["active"], 1)

        response = self.client.post(f"/admin/toggle_user/{user_before['id']}", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"User account status updated.", response.data)

        user_after = get_user_by_username(self.db_path, "patientuser")
        self.assertEqual(user_after["active"], 0)


if __name__ == "__main__":
    unittest.main()
