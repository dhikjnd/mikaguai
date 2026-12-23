"""联网搜索适配层：优先使用配置的搜索 API，否则使用 Bing 公开检索，均失败时降级。"""
import asyncio
import base64
import html
import re

import httpx

from app.config import settings


BING_URL = "https://www.bing.com/search"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def _clean(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


async def _search_configured_api(query: str) -> tuple[list[dict[str, str]], bool]:
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                settings.SEARCH_API_URL,
                json={"q": query},
                headers={"Authorization": f"Bearer {settings.SEARCH_API_KEY}"},
            )
            resp.raise_for_status()
            data = resp.json()
    except (httpx.HTTPError, ValueError):
        return [], False
    raw = data.get("results") or data.get("data") or []
    sources: list[dict[str, str]] = []
    for item in raw[:5]:
        if not isinstance(item, dict):
            continue
        sources.append(
            {
                "title": str(item.get("title") or ""),
                "url": str(item.get("url") or ""),
                "snippet": str(item.get("snippet") or item.get("content") or ""),
            }
        )
    return sources, True


async def _search_bing(query: str) -> tuple[list[dict[str, str]], bool]:
    q = query.strip()
    resp = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(
                    BING_URL,
                    params={"q": q, "setlang": "zh-CN", "cc": "CN"},
                    headers={"User-Agent": UA},
                )
                resp.raise_for_status()
            break
        except httpx.HTTPError:
            resp = None
            if attempt < 2:
                await asyncio.sleep(0.6 * (attempt + 1))
    if resp is None:
        return [], False

    sources: list[dict[str, str]] = []
    for block in re.findall(r'<li class="b_algo".*?</li>', resp.text, re.S)[:5]:
        match = re.search(r'<h2[^>]*>\s*<a([^>]*)>(.*?)</a>', block, re.S)
        if not match:
            continue
        href = re.search(r'href="([^"]+)"', match.group(1))
        if not href:
            continue
        url = html.unescape(href.group(1))
        if url.startswith("https://www.bing.com/ck/a"):
            u = re.search(r"[?&]u=a1([^&]+)", url)
            if u:
                raw = u.group(1) + "=" * (-len(u.group(1)) % 4)
                try:
                    url = base64.urlsafe_b64decode(raw).decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    continue
        title = _clean(match.group(2))
        snippet_match = re.search(r'<p[^>]*>(.*?)</p>', block, re.S)
        snippet = _clean(snippet_match.group(1)) if snippet_match else ""
        if url.startswith("http"):
            sources.append({"title": title, "url": url, "snippet": snippet})
    return sources, bool(sources)


async def search_web(query: str) -> tuple[list[dict[str, str]], bool]:
    """返回 (sources, available)。available=False 表示搜索服务不可用，对话可降级继续。"""
    if settings.SEARCH_API_URL and settings.SEARCH_API_KEY:
        return await _search_configured_api(query)
    return await _search_bing(query)
