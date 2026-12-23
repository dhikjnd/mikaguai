"""DeepSeek 兼容接口的 SSE 流式客户端：使用 httpx stream() 边收边转，统一输出 reasoning / delta / usage 事件。"""
import json
from collections.abc import AsyncIterator

import httpx

from app.config import settings


class UpstreamError(Exception):
    """上游调用异常，消息已脱敏，可安全返回前端。"""


class _RetryWithoutThinking(Exception):
    """上游不支持 thinking 参数，需要去掉参数重试。"""


def _sanitize(text: str) -> str:
    cleaned = text.replace(settings.DEEPSEEK_API_KEY, "***") if settings.DEEPSEEK_API_KEY else text
    return cleaned[:300]


async def _stream_once(
    client: httpx.AsyncClient,
    url: str,
    headers: dict[str, str],
    payload: dict,
    enable_deep_think: bool,
) -> AsyncIterator[tuple[str, str | dict]]:
    async with client.stream("POST", url, headers=headers, json=payload) as resp:
        if resp.status_code == 400 and "thinking" in payload:
            await resp.aread()
            raise _RetryWithoutThinking()
        if resp.status_code >= 400:
            body = (await resp.aread()).decode("utf-8", "ignore")
            raise UpstreamError(f"DeepSeek 接口返回 {resp.status_code}: {_sanitize(body)}")

        in_think_tag = False
        async for line in resp.aiter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if not data or data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue

            usage = chunk.get("usage")
            if usage:
                yield ("usage", usage)

            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            reasoning = delta.get("reasoning_content") or ""
            content = delta.get("content") or ""

            if reasoning:
                yield ("reasoning", reasoning)
            if content:
                # 兼容以 思考标签输出思考过程的模型
                if enable_deep_think and not reasoning:
                    buf = content
                    while buf:
                        if not in_think_tag:
                            idx = buf.find("<" + "think" + ">")
                            if idx == -1:
                                yield ("delta", buf)
                                buf = ""
                            else:
                                if idx:
                                    yield ("delta", buf[:idx])
                                buf = buf[idx + 7:]
                                in_think_tag = True
                        else:
                            idx = buf.find("<" + "/think" + ">")
                            if idx == -1:
                                yield ("reasoning", buf)
                                buf = ""
                            else:
                                yield ("reasoning", buf[:idx])
                                buf = buf[idx + 8:]
                                in_think_tag = False
                else:
                    yield ("delta", content)


async def stream_chat(
    history: list[dict[str, str]],
    model: str,
    enable_deep_think: bool = False,
) -> AsyncIterator[tuple[str, str | dict]]:
    if not settings.DEEPSEEK_API_KEY:
        raise UpstreamError("未配置 DEEPSEEK_API_KEY，请在 .env 中填写后重启服务")

    url = settings.DEEPSEEK_BASE_URL.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload: dict = {
        "model": settings.model_map.get(model, settings.DEEPSEEK_MODEL_FLASH),
        "messages": history,
        "stream": True,
        "thinking": {"type": "enabled" if enable_deep_think else "disabled"},
    }

    timeout = httpx.Timeout(120.0, connect=10.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                async for event in _stream_once(client, url, headers, payload, enable_deep_think):
                    yield event
            except _RetryWithoutThinking:
                # 部分旧版模型不支持 thinking 参数：去掉参数重试，深度思考时回退 reasoning 模型
                payload.pop("thinking", None)
                if enable_deep_think:
                    payload["model"] = settings.DEEPSEEK_MODEL_V4_PRO
                async for event in _stream_once(client, url, headers, payload, enable_deep_think):
                    yield event
    except httpx.HTTPError as exc:
        raise UpstreamError(f"DeepSeek 网络异常: {_sanitize(str(exc))}") from exc
