"""T4 SSE 对话主链路测试（Mock 上游，不依赖真实 API Key）：
python -m unittest discover -s backend/tests -v
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db import SessionLocal, init_db  # noqa: E402
from app.llm import UpstreamError  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Conversation, Message, User  # noqa: E402


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = block.splitlines()
        event = next((l[7:].strip() for l in lines if l.startswith("event:")), "")
        data = next((l[6:].strip() for l in lines if l.startswith("data:")), "")
        if event:
            import json
            events.append((event, json.loads(data)))
    return events


async def fake_stream(history, model, enable_deep_think=False):
    if enable_deep_think:
        yield ("reasoning", "先分析一下问题")
    yield ("delta", "**你好**")
    yield ("delta", "，这是流式回答")
    yield ("usage", {"prompt_tokens": 10, "completion_tokens": 8})


async def failing_stream(history, model, enable_deep_think=False):
    raise UpstreamError("模拟上游失败")
    yield  # pragma: no cover


class ChatApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()
        cls.client = TestClient(app)
        cls.user_a = "t4_user_a"
        cls.user_b = "t4_user_b"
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
        cls.headers_b = {
            "Authorization": "Bearer "
            + cls.client.post(
                "/api/auth/login", json={"username": cls.user_b, "password": "secret123"}
            ).json()["access_token"]
        }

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

    def _create_conv(self, headers=None) -> int:
        r = self.client.post("/api/conversations", json={}, headers=headers or self.headers_a)
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()["id"]

    def test_01_auth_and_isolation(self):
        conv_id = self._create_conv()
        r = self.client.post(
            "/api/chat/stream", json={"conversation_id": conv_id, "content": "你好"}
        )
        self.assertEqual(r.status_code, 401, r.text)
        with patch("app.routers.chat.stream_chat", fake_stream):
            r = self.client.post(
                "/api/chat/stream",
                json={"conversation_id": conv_id, "content": "你好"},
                headers=self.headers_b,
            )
        self.assertEqual(r.status_code, 404, r.text)

    def test_02_stream_success_and_persistence(self):
        conv_id = self._create_conv()
        with patch("app.routers.chat.stream_chat", fake_stream):
            r = self.client.post(
                "/api/chat/stream",
                json={
                    "conversation_id": conv_id,
                    "content": "介绍一下流式输出",
                    "model": "v4 Pro",
                    "enable_deep_think": True,
                },
                headers=self.headers_a,
            )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn("text/event-stream", r.headers["content-type"])
        events = parse_sse(r.text)
        names = [e[0] for e in events]
        self.assertEqual(names, ["meta", "reasoning", "delta", "delta", "done"])
        self.assertEqual(
            "".join(d["delta"] for e, d in events if e == "delta"),
            "**你好**，这是流式回答",
        )

        with SessionLocal() as db:
            conv = db.get(Conversation, conv_id)
            self.assertEqual(conv.title, "介绍一下流式输出")
            msgs = db.scalars(
                select(Message).where(Message.conversation_id == conv_id).order_by(Message.id)
            ).all()
            self.assertEqual(len(msgs), 2)
            self.assertEqual(msgs[0].role, "user")
            self.assertEqual(msgs[1].content, "**你好**，这是流式回答")
            self.assertEqual(msgs[1].reasoning_content, "先分析一下问题")
            self.assertEqual(msgs[1].model, "v4 Pro")

    def test_03_web_search_event(self):
        conv_id = self._create_conv()
        sources = [{"title": "DeepSeek", "url": "https://example.com", "snippet": "示例摘要"}]
        with patch("app.routers.chat.stream_chat", fake_stream), patch(
            "app.routers.chat.search_web", return_value=(sources, True)
        ):
            r = self.client.post(
                "/api/chat/stream",
                json={
                    "conversation_id": conv_id,
                    "content": "最新消息",
                    "enable_web_search": True,
                },
                headers=self.headers_a,
            )
        self.assertEqual(r.status_code, 200, r.text)
        events = parse_sse(r.text)
        self.assertEqual(events[1][0], "search")
        self.assertEqual(events[1][1]["sources"], sources)
        with SessionLocal() as db:
            msgs = db.scalars(
                select(Message).where(Message.conversation_id == conv_id).order_by(Message.id)
            ).all()
            self.assertEqual(msgs[1].search_sources, sources)

    def test_04_upstream_error_no_orphan(self):
        conv_id = self._create_conv()
        with patch("app.routers.chat.stream_chat", failing_stream):
            r = self.client.post(
                "/api/chat/stream",
                json={"conversation_id": conv_id, "content": "触发错误"},
                headers=self.headers_a,
            )
        self.assertEqual(r.status_code, 200, r.text)
        events = parse_sse(r.text)
        self.assertEqual(events[-1][0], "error")
        self.assertIn("模拟上游失败", events[-1][1]["message"])
        with SessionLocal() as db:
            msgs = db.scalars(
                select(Message).where(Message.conversation_id == conv_id)
            ).all()
            self.assertEqual(len(msgs), 1)
            self.assertEqual(msgs[0].role, "user")

    def test_05_reasoning_level_mapping(self):
        conv_id = self._create_conv()
        captured: list[bool] = []

        async def capture_stream(history, model, enable_deep_think=False):
            captured.append(enable_deep_think)
            yield ("delta", "ok")

        with patch("app.routers.chat.stream_chat", capture_stream):
            for level in ("low", "high", "max"):
                r = self.client.post(
                    "/api/chat/stream",
                    json={"conversation_id": conv_id, "content": "hi", "reasoning_level": level},
                    headers=self.headers_a,
                )
                self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(captured, [False, True, True])


if __name__ == "__main__":
    unittest.main()
