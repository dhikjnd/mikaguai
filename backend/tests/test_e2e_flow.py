"""T9 全功能端到端联调（真实 MySQL + 真实 SSE 解析 + 模拟上游）。"""
import json
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "tests"))

from app.db import SessionLocal, init_db  # noqa: E402
from app.llm import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Conversation, Message, User  # noqa: E402
from mock_deepseek import MockDeepSeekServer  # noqa: E402


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = block.splitlines()
        event = next((l[7:].strip() for l in lines if l.startswith("event:")), "")
        data = next((l[6:].strip() for l in lines if l.startswith("data:")), "")
        if event:
            events.append((event, json.loads(data)))
    return events


class E2EFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mock = MockDeepSeekServer()
        cls.mock.start()
        cls.orig = (
            settings.DEEPSEEK_API_KEY, settings.DEEPSEEK_BASE_URL,
            settings.SEARCH_API_URL, settings.SEARCH_API_KEY,
        )
        settings.DEEPSEEK_API_KEY = "sk-mock-for-test"
        settings.DEEPSEEK_BASE_URL = cls.mock.base_url
        settings.SEARCH_API_URL = cls.mock.base_url + "/search"
        settings.SEARCH_API_KEY = "sk-search-test"
        init_db()
        cls.client = TestClient(app)
        cls.user_a = "t9_e2e_a"
        cls.user_b = "t9_e2e_b"
        for name in (cls.user_a, cls.user_b):
            r = cls.client.post(
                "/api/auth/register", json={"username": name, "password": "secret123"}
            )
            assert r.status_code == 201, r.text
        cls.headers_a = {
            "Authorization": "Bearer "
            + cls.client.post(
                "/api/auth/login", json={"username": cls.user_a, "password": "secret123"}
            ).json()["access_token"]
        }

    @classmethod
    def tearDownClass(cls) -> None:
        (
            settings.DEEPSEEK_API_KEY, settings.DEEPSEEK_BASE_URL,
            settings.SEARCH_API_URL, settings.SEARCH_API_KEY,
        ) = cls.orig
        cls.mock.stop()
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

    def test_full_journey(self):
        c = self.client
        self.assertEqual(c.get("/api/health").json(), {"status": "ok", "db": "ok"})

        conv = c.post("/api/conversations", json={}, headers=self.headers_a).json()
        conv_id = conv["id"]
        self.assertEqual(conv["title"], "新会话")

        r = c.post(
            "/api/chat/stream",
            json={
                "conversation_id": conv_id,
                "content": "用表格列出前端框架",
                "model": "v4 Pro",
                "enable_deep_think": True,
                "enable_web_search": True,
            },
            headers=self.headers_a,
        )
        self.assertEqual(r.status_code, 200, r.text)
        events = parse_sse(r.text)
        self.assertEqual(events[0][0], "meta")
        self.assertEqual(events[1][0], "search")
        self.assertTrue(events[1][1]["available"])
        self.assertEqual(events[1][1]["sources"][0]["title"], "DeepSeek 文档")
        self.assertEqual(events[2][0], "reasoning")
        self.assertIn("先梳理要点", events[2][1]["delta"])
        self.assertIn("delta", [e[0] for e in events])
        self.assertEqual(events[-1][0], "done")

        body = "".join(d["delta"] for e, d in events if e == "delta")
        self.assertIn("| 项 | 值 |", body)
        self.assertIn("参考 [1]", body)

        rows = c.get(f"/api/conversations/{conv_id}/messages", headers=self.headers_a).json()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["role"], "user")
        self.assertEqual(rows[1]["role"], "assistant")
        self.assertEqual(rows[1]["content"], body)
        self.assertEqual(rows[1]["reasoning_content"], "先梳理要点再作答")
        self.assertEqual(rows[1]["model"], "v4 Pro")
        self.assertEqual(rows[1]["search_sources"], events[1][1]["sources"])

        renamed = c.patch(
            f"/api/conversations/{conv_id}", json={"title": "前端框架对比"}, headers=self.headers_a
        )
        self.assertEqual(renamed.status_code, 200, renamed.text)
        self.assertEqual(renamed.json()["title"], "前端框架对比")

        # 边界条件
        self.assertEqual(
            c.post("/api/chat/stream", json={"conversation_id": conv_id, "content": "   "},
                   headers=self.headers_a).status_code, 422,
        )
        self.assertEqual(
            c.post("/api/chat/stream", json={"conversation_id": conv_id, "content": "x" * 8001},
                   headers=self.headers_a).status_code, 422,
        )
        self.assertEqual(
            c.post("/api/chat/stream", json={"conversation_id": conv_id, "content": "hi", "model": "unknown"},
                   headers=self.headers_a).status_code, 422,
        )

        # 跨用户隔离与删除
        self.assertEqual(c.get(f"/api/conversations/{conv_id}/messages").status_code, 401)
        self.assertEqual(
            c.delete(f"/api/conversations/{conv_id}", headers=self.headers_a).status_code, 204
        )
        self.assertEqual(
            c.get(f"/api/conversations/{conv_id}/messages", headers=self.headers_a).status_code, 404
        )

        # 再次对话验证最短 model 路径与默认标题自动命名
        conv2 = c.post("/api/conversations", json={}, headers=self.headers_a).json()
        r2 = c.post(
            "/api/chat/stream",
            json={"conversation_id": conv2["id"], "content": "你好"},
            headers=self.headers_a,
        )
        self.assertEqual(r2.status_code, 200, r2.text)
        self.assertEqual(parse_sse(r2.text)[-1][0], "done")
        self.assertEqual(
            c.get("/api/conversations", headers=self.headers_a).json()[0]["title"], "你好"
        )


if __name__ == "__main__":
    unittest.main()
