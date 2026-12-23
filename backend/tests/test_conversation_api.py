"""T3 会话管理接口冒烟测试：python -m unittest discover -s backend/tests -v"""
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db import SessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Conversation, Message, User  # noqa: E402


class ConversationApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()
        cls.client = TestClient(app)
        cls.user_a = "t3_user_a"
        cls.user_b = "t3_user_b"
        for name in (cls.user_a, cls.user_b):
            r = cls.client.post(
                "/api/auth/register", json={"username": name, "password": "secret123"}
            )
            assert r.status_code == 201, r.text
        cls.token_a = cls.client.post(
            "/api/auth/login", json={"username": cls.user_a, "password": "secret123"}
        ).json()["access_token"]
        cls.token_b = cls.client.post(
            "/api/auth/login", json={"username": cls.user_b, "password": "secret123"}
        ).json()["access_token"]
        cls.headers_a = {"Authorization": f"Bearer {cls.token_a}"}
        cls.headers_b = {"Authorization": f"Bearer {cls.token_b}"}

    @classmethod
    def tearDownClass(cls) -> None:
        with SessionLocal() as db:
            users = db.scalars(
                select(User).where(User.username.in_([cls.user_a, cls.user_b]))
            ).all()
            for user in users:
                conv_ids = db.scalars(
                    select(Conversation.id).where(Conversation.user_id == user.id)
                ).all()
                if conv_ids:
                    db.execute(delete(Message).where(Message.conversation_id.in_(conv_ids)))
                    db.execute(delete(Conversation).where(Conversation.id.in_(conv_ids)))
                db.delete(user)
            db.commit()

    def test_01_crud_and_isolation(self):
        r = self.client.get("/api/conversations")
        self.assertEqual(r.status_code, 401, r.text)

        r = self.client.post("/api/conversations", json={}, headers=self.headers_a)
        self.assertEqual(r.status_code, 201, r.text)
        conv_id = r.json()["id"]
        self.assertEqual(r.json()["title"], "新会话")
        self.assertEqual(r.json()["model"], "flash")

        # B 不可见、不可重命名、不可删除 A 的会话
        self.assertEqual(self.client.get("/api/conversations", headers=self.headers_b).json(), [])
        self.assertEqual(
            self.client.patch(
                f"/api/conversations/{conv_id}",
                json={"title": "篡改"},
                headers=self.headers_b,
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(f"/api/conversations/{conv_id}", headers=self.headers_b).status_code,
            404,
        )

        r = self.client.patch(
            f"/api/conversations/{conv_id}",
            json={"title": "重命名成功"},
            headers=self.headers_a,
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["title"], "重命名成功")

        r = self.client.get(f"/api/conversations/{conv_id}/messages", headers=self.headers_a)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), [])

        r = self.client.post(
            "/api/conversations", json={"title": "自定义标题", "model": "v4 Pro"},
            headers=self.headers_a,
        )
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["model"], "v4 Pro")

        r = self.client.get("/api/conversations", headers=self.headers_a)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(len(r.json()), 2)
        self.assertEqual(r.json()[0]["title"], "自定义标题")

        r = self.client.delete(f"/api/conversations/{conv_id}", headers=self.headers_a)
        self.assertEqual(r.status_code, 204, r.text)
        self.assertEqual(
            self.client.get(f"/api/conversations/{conv_id}/messages", headers=self.headers_a).status_code,
            404,
        )

    def test_02_validation(self):
        r = self.client.patch(
            "/api/conversations/1", json={"title": "   "}, headers=self.headers_a
        )
        self.assertEqual(r.status_code, 422, r.text)


if __name__ == "__main__":
    unittest.main()
