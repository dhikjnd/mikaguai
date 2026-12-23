"""SSE 流式对话主链路：落库用户消息 → 可选联网检索 → 转发上游流 → 落库助手回复。"""
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal, get_db
from app.llm import UpstreamError, stream_chat
from app.models import Conversation, Message, User
from app.routers.conversations import _owned_conversation
from app.schemas import ChatRequest
from app.search import search_web
from app.security import get_current_user


router = APIRouter(prefix="/api/chat", tags=["chat"])


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


_WEEKDAYS = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")


def _current_date_prompt() -> str:
    beijing = datetime.now(timezone(timedelta(hours=8)))
    return (
        f"当前北京时间：{beijing:%Y年%m月%d日} {_WEEKDAYS[beijing.weekday()]} {beijing:%H:%M}。"
        "回答涉及今天/昨天/明天、星期、节气、日期或时效信息时，一律以该时间为准；"
        "若搜索结果或历史消息中出现与此不一致的旧日期，以系统当前时间为准并说明。"
    )


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/stream")
async def stream_chat_endpoint(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=422, detail="消息内容不能为空")

    conv = _owned_conversation(db, payload.conversation_id, current_user.id)
    if conv.title == "新会话":
        conv.title = (content[:20] + "…") if len(content) > 20 else content
    conv.updated_at = _now()
    db.add(
        Message(
            conversation_id=conv.id,
            user_id=current_user.id,
            role="user",
            content=content,
            model=payload.model,
        )
    )
    assistant = Message(
        conversation_id=conv.id,
        user_id=current_user.id,
        role="assistant",
        content="",
        model=payload.model,
    )
    db.add(assistant)
    db.commit()
    db.refresh(assistant)
    assistant_id = assistant.id

    rows = db.scalars(
        select(Message)
        .where(
            Message.conversation_id == conv.id,
            Message.user_id == current_user.id,
        )
        .order_by(Message.id.asc())
        .limit(21)
    ).all()
    history = [
        {"role": "system", "content": _current_date_prompt()},
        *[{"role": m.role, "content": m.content} for m in rows if m.content.strip()],
    ]

    level = payload.reasoning_level
    thinking_enabled = payload.enable_deep_think if level is None else level in ("high", "max")
    if level == "max":
        history = [
            {"role": "system", "content": "请对问题进行尽可能深入、周密的分步推理后再作答。"},
            *history,
        ]

    return StreamingResponse(
        _event_stream(
            conversation_id=conv.id,
            user_id=current_user.id,
            assistant_id=assistant_id,
            history=history,
            model=payload.model,
            enable_deep_think=thinking_enabled,
            reasoning_level=level or ("high" if thinking_enabled else "low"),
            enable_web_search=payload.enable_web_search,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def _event_stream(
    conversation_id: int,
    user_id: int,
    assistant_id: int,
    history: list[dict[str, str]],
    model: str,
    enable_deep_think: bool,
    enable_web_search: bool,
    reasoning_level: str = "high",
):
    yield _sse(
        "meta",
        {
            "conversation_id": conversation_id,
            "message_id": assistant_id,
            "model": model,
            "deep_think": enable_deep_think,
            "reasoning_level": reasoning_level,
            "web_search": enable_web_search,
        },
    )

    sources: list[dict[str, str]] = []
    if enable_web_search:
        sources, available = await search_web(history[-1]["content"])
        yield _sse("search", {"sources": sources, "available": available})
        if sources:
            context = "\n".join(
                f"[{i + 1}] {s['title']} {s['url']}: {s['snippet']}"
                for i, s in enumerate(sources)
            )
            history = [
                {
                    "role": "system",
                    "content": (
                        "以下是本轮实时联网检索到的结果，视为权威实时信息（包括实时天气数据）。"
                        "请直接依据这些结果回答用户问题，并在对应句末用 [1]、[2] 等标注引用来源；"
                        "不要否认自己已联网检索，也不要说没有联网或天气查询能力；"
                        "若搜索结果片段里的日期/星期与系统当前北京时间不一致，以系统当前日期为准，不要沿用旧日期；"
                        "仅当所有结果与问题确实无关时，才说明检索结果不足以回答。\n" + context
                    ),
                },
                *history,
            ]

    reasoning_parts: list[str] = []
    content_parts: list[str] = []
    usage: dict | None = None
    error: str | None = None

    try:
        try:
            async for kind, value in stream_chat(history, model, enable_deep_think):
                if kind == "reasoning":
                    reasoning_parts.append(str(value))
                    yield _sse("reasoning", {"delta": value})
                elif kind == "delta":
                    content_parts.append(str(value))
                    yield _sse("delta", {"delta": value})
                elif kind == "usage":
                    usage = value  # type: ignore[assignment]
        except UpstreamError as exc:
            error = str(exc)
            yield _sse("error", {"message": error})
    finally:
        # 客户端中断或上游异常时也落库已生成部分，避免残留空占位记录
        _persist_assistant(
            conversation_id, user_id, assistant_id,
            "".join(content_parts), "".join(reasoning_parts) or None, sources,
        )

    if error is None:
        yield _sse("done", {"message_id": assistant_id, "usage": usage})


def _persist_assistant(
    conversation_id: int,
    user_id: int,
    assistant_id: int,
    full_content: str,
    full_reasoning: str | None,
    sources: list[dict[str, str]],
) -> None:
    with SessionLocal() as db:
        msg = db.get(Message, assistant_id)
        if msg is not None:
            if not full_content and not full_reasoning:
                db.delete(msg)
            else:
                msg.content = full_content
                msg.reasoning_content = full_reasoning
                msg.search_sources = sources or None
        conv = db.get(Conversation, conversation_id)
        if conv is not None and conv.user_id == user_id:
            conv.updated_at = _now()
        db.commit()
