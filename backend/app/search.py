"""联网搜索适配层：未配置搜索服务时降级返回空来源，不中断对话。"""
import httpx

from app.config import settings


async def search_web(query: str) -> tuple[list[dict[str, str]], bool]:
    """返回 (sources, available)。available=False 表示搜索服务未配置或不可用。"""
    if not settings.SEARCH_API_URL or not settings.SEARCH_API_KEY:
        return [], False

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
