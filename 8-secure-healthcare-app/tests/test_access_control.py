import unittest

from db.sqlite_auth import get_user_by_username, toggle_user_active
from tests.helpers import AppTestCase

PAGES = {
    "adminuser": ("/admin/dashboard", b"Admin Dashboard"),
    "clinicianuser": ("/clinician/dashboard", b"Clinician Dashboard"),
    "patientuser": ("/patient/dashboard", b"Alice Johnson"),
}


class TestAccessControl(AppTestCase):
    def test_every_role_against_every_page(self):
        for user in PAGES:
            self.client = self.app.test_client()
            self.login(user)
            for owner, (url, text) in PAGES.items():
                with self.subTest(user=user, url=url):
                    response = self.client.get(url)
                    if user == owner:
                        self.assertEqual(response.status_code, 200)
                        self.assertIn(text, response.data)
                    else:
                        self.assertEqual(response.status_code, 403)

    def test_patient_cannot_open_a_clinician_record_page(self):
        self.login("patientuser")
        self.assertEqual(self.client.get("/clinician/patient/P001").status_code, 403)

    def test_denied_access_is_logged(self):
        self.login("patientuser")
        with self.assertLogs(level="WARNING") as logs:
            self.client.get("/admin/dashboard")
        self.assertIn("Access denied: user patientuser", logs.output[0])

    def test_deactivated_user_is_logged_out_at_once(self):
        self.login("clinicianuser")
        user = get_user_by_username(self.db_path, "clinicianuser")
        toggle_user_active(self.db_path, user["id"])
        self.assertEqual(self.client.get("/clinician/dashboard").status_code, 302)

    def test_admin_cannot_deactivate_own_account(self):
        self.login("adminuser")
        user = get_user_by_username(self.db_path, "adminuser")
        self.client.post(f"/admin/toggle_user/{user['id']}")
        self.assertEqual(get_user_by_username(self.db_path, "adminuser")["active"], 1)


if __name__ == "__main__":
    unittest.main()
