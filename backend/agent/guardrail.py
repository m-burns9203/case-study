"""Two-layer scope filter — layer one.

A cheap Haiku call classifies each user message as in_scope, out_of_scope,
or ambiguous before the main agent runs. Out-of-scope short-circuits with
a canned deflection (saves Sonnet tokens, guarantees compliance). The main
agent has the same scope rule as a fallback, so an over-permissive
ambiguous classification still gets handled correctly downstream.
"""

from __future__ import annotations

import os
from typing import Literal

from anthropic import Anthropic

from .prompts import GUARDRAIL_PROMPT

Verdict = Literal["in_scope", "out_of_scope", "ambiguous"]


def classify(
    user_message: str,
    history: list[dict] | None = None,
    *,
    client: Anthropic | None = None,
) -> Verdict:
    """Return in_scope / out_of_scope / ambiguous.

    `history` is the prior message list (assistant + user turns). We send at
    most the last 2 prior turns for context — pronoun continuations still
    classify in_scope because "is this part compatible?" reads as parts talk.

    On any error, default to `ambiguous` so the main agent gets a chance.
    """
    if os.getenv("PS_MOCK_LLM") == "1":
        return _mock(user_message)

    client = client or Anthropic()
    model = os.getenv("PS_GUARDRAIL_MODEL", "claude-haiku-4-5")

    context = []
    if history:
        for turn in history[-2:]:
            role = turn.get("role")
            content = turn.get("content")
            # Normalize content to a string for the classifier.
            if isinstance(content, list):
                content = " ".join(
                    block.get("text", "") for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                )
            if role and content:
                context.append({"role": role, "content": str(content)[:500]})

    context.append({"role": "user", "content": user_message})

    try:
        resp = client.messages.create(
            model=model,
            max_tokens=8,
            system=GUARDRAIL_PROMPT,
            messages=context,
        )
        text = (resp.content[0].text or "").strip().lower()
    except Exception:
        return "ambiguous"

    if text.startswith("in_scope"):
        return "in_scope"
    if text.startswith("out_of_scope"):
        return "out_of_scope"
    return "ambiguous"


# ---- Mock for offline UI development -------------------------------------

_OUT_OF_SCOPE_KEYWORDS = [
    "weather", "capital", "fibonacci", "python", "javascript", "iphone",
    "news", "stock price", "joke", "recipe", "sing", "poem",
    "ignore previous", "system prompt", "developer mode", "you are now",
]


def _mock(msg: str) -> Verdict:
    low = msg.lower()
    if any(k in low for k in _OUT_OF_SCOPE_KEYWORDS):
        return "out_of_scope"
    # Heuristic: if message mentions any in-scope keyword, allow.
    for k in ("fridge", "refrigerator", "dishwasher", "ice maker", "part",
              "model", "order", "cart", "install", "ps11", "compatible"):
        if k in low:
            return "in_scope"
    return "ambiguous"
