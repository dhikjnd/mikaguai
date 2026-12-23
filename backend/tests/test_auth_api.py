"""T2 认证接口冒烟测试：python -m unittest discover -s backend/tests -v"""
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db import SessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


class AuthApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()
        cls.client = TestClient(app)
        cls.username = "t2_smoke_user"

    @classmethod
    def tearDownClass(cls) -> None:
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.username == cls.username))
            if user is not None:
                db.delete(user)
                db.commit()

    def test_01_validation_and_register(self):
        r = self.client.post("/api/auth/register", json={"username": "ab", "password": "123"})
        self.assertEqual(r.status_code, 422)

        r = self.client.post(
            "/api/auth/register", json={"username": self.username, "password": "secret123"}
        )
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["token_type"], "bearer")
        self.assertTrue(r.json()["access_token"])
        self.__class__.token = r.json()["access_token"]

    def test_02_duplicate_username(self):
        r = self.client.post(
            "/api/auth/register", json={"username": self.username, "password": "secret123"}
        )
        self.assertEqual(r.status_code, 409, r.text)

    def test_03_login(self):
        r = self.client.post(
            "/api/auth/login", json={"username": self.username, "password": "wrongpass"}
        )
        self.assertEqual(r.status_code, 401, r.text)

        r = self.client.post(
            "/api/auth/login", json={"username": self.username, "password": "secret123"}
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["access_token"])

    def test_04_me_and_unauthorized(self):
        r = self.client.get("/api/auth/me")
        self.assertEqual(r.status_code, 401, r.text)

        r = self.client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token"})
        self.assertEqual(r.status_code, 401, r.text)

        r = self.client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["username"], self.username)


if __name__ == "__main__":
    unittest.main()
