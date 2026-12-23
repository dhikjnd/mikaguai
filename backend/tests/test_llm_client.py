"""DeepSeek SSE 解析器单元测试（拦截 httpx，不依赖真实 Key）。"""
import asyncio
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import llm  # noqa: E402


class FakeResponse:
    def __init__(self, status_code: int, lines: list[str]):
        self.status_code = status_code
        self.text = ""
        self._lines = lines

    async def aread(self):
        return b""

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class FakeStreamContext:
    def __init__(self, response: FakeResponse):
        self.response = response

    async def __aenter__(self):
        return self.response

    async def __aexit__(self, *args):
        return False


def chunk(delta: dict, usage: dict | None = None) -> str:
    return "data: " + json.dumps({"choices": [{"delta": delta}], "usage": usage}, ensure_ascii=False)


class FakeClient:
    def __init__(self, *args, **kwargs):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def stream(self, method, url, headers=None, json=None):
        self.calls.append(json)
        return FakeStreamContext(
            FakeResponse(
                200,
                [
                    chunk({"reasoning_content": "思考中"}),
                    chunk({"content": "回答"}),
                    chunk({}, {"prompt_tokens": 5, "completion_tokens": 2}),
                    "data: [DONE]",
                ],
            )
        )


async def collect(agen):
    return [item async for item in agen]


class LlmParserTest(unittest.TestCase):
    def test_reasoning_and_delta_stream(self):
        with patch("app.llm.httpx.AsyncClient", FakeClient), patch.object(
            llm.settings, "DEEPSEEK_API_KEY", "sk-test"
        ):
            events = asyncio.run(
                collect(llm.stream_chat([{"role": "user", "content": "hi"}], "flash", True))
            )
        self.assertEqual(events[0], ("reasoning", "思考中"))
        self.assertEqual(events[1], ("delta", "回答"))
        self.assertEqual(events[2], ("usage", {"prompt_tokens": 5, "completion_tokens": 2}))
        self.assertEqual(len(events), 3)


if __name__ == "__main__":
    unittest.main()
