"""FastAPI app — /api/chat (SSE) and /api/session.

Session state (history + cart) lives in an in-memory dict keyed by session
id. README documents the move to Redis for production.
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any, AsyncIterator

from anthropic import Anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent import guardrail
from agent.loop import run_turn
from agent.prompts import OUT_OF_SCOPE_REPLY

load_dotenv()

app = FastAPI(title="PartSelect Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Session:
    """In-memory session — history + cart."""

    __slots__ = ("history", "cart")

    def __init__(self) -> None:
        self.history: list[dict[str, Any]] = []
        self.cart: dict[str, int] = {}


SESSIONS: dict[str, Session] = {}
HISTORY_CAP = 40


def _get_session(session_id: str) -> Session:
    sess = SESSIONS.get(session_id)
    if sess is None:
        sess = Session()
        SESSIONS[session_id] = sess
    return sess


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "mock_llm": os.getenv("PS_MOCK_LLM") == "1",
        "agent_model": os.getenv("PS_AGENT_MODEL", "claude-sonnet-4-6"),
        "guardrail_model": os.getenv("PS_GUARDRAIL_MODEL", "claude-haiku-4-5"),
    }


@app.post("/api/session")
def new_session() -> dict[str, str]:
    sid = uuid.uuid4().hex
    SESSIONS[sid] = Session()
    return {"session_id": sid}


@app.get("/api/session/{session_id}/cart")
def get_cart(session_id: str) -> dict[str, Any]:
    from tools.cart import _summary
    sess = SESSIONS.get(session_id)
    if not sess:
        raise HTTPException(404, "session not found")
    return _summary(sess.cart)


@app.post("/api/chat")
async def chat(req: ChatRequest) -> StreamingResponse:
    sid = req.session_id or uuid.uuid4().hex
    sess = _get_session(sid)
    user_msg = (req.message or "").strip()
    if not user_msg:
        raise HTTPException(400, "message required")

    return StreamingResponse(
        _sse_stream(sess, user_msg, sid),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


async def _sse_stream(
    sess: Session, user_msg: str, sid: str
) -> AsyncIterator[bytes]:
    yield _sse({"type": "session", "session_id": sid})

    verdict = guardrail.classify(user_msg, sess.history)
    yield _sse({"type": "guardrail", "verdict": verdict})

    sess.history.append({"role": "user", "content": user_msg})

    if verdict == "out_of_scope":
        sess.history.append({
            "role": "assistant",
            "content": [{"type": "text", "text": OUT_OF_SCOPE_REPLY}],
        })
        yield _sse({"type": "text_delta", "text": OUT_OF_SCOPE_REPLY})
        yield _sse({"type": "done", "stop_reason": "out_of_scope"})
        _trim(sess)
        return

    client = None
    if os.getenv("PS_MOCK_LLM") != "1":
        client = Anthropic()

    try:
        async for evt in run_turn(sess.history, sess.cart, client=client):
            yield _sse(evt)
    except Exception as e:
        yield _sse({"type": "error", "message": str(e)})
        yield _sse({"type": "done", "stop_reason": "error"})

    _trim(sess)


def _sse(payload: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")


def _trim(sess: Session) -> None:
    """Keep the most recent HISTORY_CAP messages — drop oldest user/assistant pairs."""
    if len(sess.history) <= HISTORY_CAP:
        return
    sess.history[:] = sess.history[-HISTORY_CAP:]
