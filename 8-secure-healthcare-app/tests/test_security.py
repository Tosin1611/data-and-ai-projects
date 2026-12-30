import re
import unittest

from db.sqlite_auth import get_user_by_username, toggle_user_active
from tests.helpers import AppTestCase


class TestLoginProtection(AppTestCase):
    def test_account_locks_after_five_failures(self):
        for _ in range(5):
            self.login("adminuser", "wrongpass123")
        response = self.login("adminuser")        # even the right password is now refused
        self.assertEqual(response.status_code, 429)
        self.assertIn(b"Too many failed attempts", response.data)

    def test_all_failures_look_the_same(self):
        user = get_user_by_username(self.db_path, "patientuser")
        toggle_user_active(self.db_path, user["id"])
        for username, password in [("nobody_here", "password123"), ("adminuser", "wrongpass123"),
                                   ("patientuser", "password123"), ("bad name!", "x")]:
            with self.subTest(username=username):
                self.assertIn(b"Invalid username or password.", self.login(username, password).data)

    def test_demo_passwords_are_not_shown(self):
        self.assertNotIn(b"adminpass", self.client.get("/login").data)

    def test_logout_by_link_is_refused(self):
        self.assertEqual(self.client.get("/logout").status_code, 405)

    def test_no_store_header(self):
        self.assertEqual(self.client.get("/login").headers["Cache-Control"], "no-store")


class TestCsrf(AppTestCase):
    extra_config = {"WTF_CSRF_ENABLED": True}

    def token(self, url):
        return re.search(r'name="csrf_token" value="([^"]+)"', self.client.get(url).text)[1]

    def test_form_without_token_is_refused(self):
        self.assertEqual(self.login("adminuser").status_code, 400)

    def test_every_form_carries_a_token(self):
        for user, url in [("adminuser", "/admin/dashboard"), ("clinicianuser", "/clinician/patient/P001"),
                          ("clinicianuser", "/clinician/dashboard"), ("patientuser", "/patient/dashboard")]:
            self.client = self.app.test_client()
            response = self.client.post("/login", data={
                "username": user, "password": "password123", "csrf_token": self.token("/login")})
            self.assertEqual(response.status_code, 302)
            page = self.client.get(url).text
            with self.subTest(url=url):
                self.assertEqual(page.count('<form method="POST"'), page.count('name="csrf_token"'))


if __name__ == "__main__":
    unittest.main()
