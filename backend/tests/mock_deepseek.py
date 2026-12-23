"""测试用 DeepSeek SSE 模拟服务，供 T9 端到端联调使用。"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class MockHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/search":
            payload = json.dumps({
                "results": [{
                    "title": "DeepSeek 文档",
                    "url": "https://api-docs.deepseek.com",
                    "snippet": "流式对话与深度思考接口说明",
                }]
            }, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        model = body.get("model", "")
        enable_think = "thinking" in body or "reasoner" in model
        has_search = any(
            m.get("role") == "system"
            and ("联网搜索结果" in m.get("content", "") or "实时联网检索" in m.get("content", ""))
            for m in body.get("messages", [])
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if enable_think:
            self._send({"choices": [{"delta": {"reasoning_content": "先梳理要点再作答"}}]})
        self._send({
            "choices": [{"delta": {"content": "## 回答\n\n| 项 | 值 |\n|---|---|\n| A | 1 |\n"}}]
        })
        if has_search:
            self._send({"choices": [{"delta": {"content": "\n\n参考 [1]"}}]})
        self._send({"usage": {"prompt_tokens": 12, "completion_tokens": 20}})
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def _send(self, payload: dict):
        self.wfile.write(("data: " + json.dumps(payload, ensure_ascii=False) + "\n\n").encode("utf-8"))
        self.wfile.flush()


class MockDeepSeekServer:
    def __init__(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self):
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
