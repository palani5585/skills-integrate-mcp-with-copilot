import os
import sys
import unittest
from copy import deepcopy
from pathlib import Path

from pwdlib import PasswordHash
from fastapi.testclient import TestClient


test_password_hasher = PasswordHash.recommended()
os.environ.update({
    "SESSION_SECRET_KEY": "test-session-secret",
    "SESSION_COOKIE_SECURE": "true",
    "ADMIN_USERNAME": "test-admin",
    "ADMIN_PASSWORD_HASH": test_password_hasher.hash("admin-password"),
    "TEACHER_USERNAME": "test-teacher",
    "TEACHER_PASSWORD_HASH": test_password_hasher.hash("teacher-password"),
    "STUDENT_USERNAME": "test-student",
    "STUDENT_PASSWORD_HASH": test_password_hasher.hash("student-password"),
})
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import app as app_module


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.activities = deepcopy(app_module.activities)
        self.client = TestClient(app_module.app, base_url="https://testserver")

    def tearDown(self):
        app_module.activities.clear()
        app_module.activities.update(self.activities)
        self.client.close()

    def login(self, username="test-admin", password="admin-password"):
        response = self.client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["csrf_token"]

    def test_login_logout_and_session_expiration(self):
        login_response = self.client.post(
            "/auth/login",
            json={"username": "test-admin", "password": "admin-password"},
        )
        self.assertEqual(login_response.status_code, 200)
        cookie = login_response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=lax", cookie)
        self.assertIn("secure", cookie)
        csrf_token = login_response.json()["csrf_token"]
        self.assertEqual(self.client.get("/auth/me").json()["role"], "administrator")

        response = self.client.post(
            "/auth/logout",
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/auth/me").status_code, 401)

    def test_invalid_and_unknown_user_errors_are_indistinguishable(self):
        invalid_password = self.client.post(
            "/auth/login",
            json={"username": "test-admin", "password": "wrong-password"},
        )
        unknown_user = self.client.post(
            "/auth/login",
            json={"username": "unknown", "password": "wrong-password"},
        )
        self.assertEqual(invalid_password.status_code, 401)
        self.assertEqual(unknown_user.status_code, 401)
        self.assertEqual(invalid_password.json(), unknown_user.json())

    def test_public_activity_listing_does_not_expose_participant_emails(self):
        response = self.client.get("/activities")
        chess_club = response.json()["Chess Club"]
        self.assertEqual(chess_club["participant_count"], 2)
        self.assertNotIn("participants", chess_club)
        self.assertNotIn("michael@mergington.edu", response.text)

    def test_staff_can_manage_registrations_with_csrf_token(self):
        csrf_token = self.login()
        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "new-student@mergington.edu"},
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "new-student@mergington.edu",
            self.client.get("/activities").json()["Chess Club"]["participants"],
        )

    def test_teacher_can_manage_registrations(self):
        csrf_token = self.login("test-teacher", "teacher-password")
        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "new-student@mergington.edu"},
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(response.status_code, 200)

    def test_student_cannot_manage_registrations(self):
        csrf_token = self.login("test-student", "student-password")
        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "new-student@mergington.edu"},
            headers={"X-CSRF-Token": csrf_token},
        )
        self.assertEqual(response.status_code, 403)

    def test_staff_mutation_requires_csrf_token(self):
        self.login()
        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "new-student@mergington.edu"},
        )
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_manage_registrations(self):
        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "new-student@mergington.edu"},
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
