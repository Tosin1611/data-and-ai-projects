import unittest

from tests.helpers import AppTestCase


class TestLogin(AppTestCase):
    def test_correct_login_reaches_dashboard(self):
        self.assertIn(b"Admin Dashboard", self.login("adminuser").data)

    def test_wrong_password_is_rejected(self):
        response = self.login("adminuser", "wrongpass123")
        self.assertIn(b"Invalid username or password.", response.data)
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)

    def test_logout_ends_the_session(self):
        self.login("adminuser")
        self.client.post("/logout")
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)


if __name__ == "__main__":
    unittest.main()
