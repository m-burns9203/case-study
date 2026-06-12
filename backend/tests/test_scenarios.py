"""End-to-end scenario tests using the mock-LLM path.

These exercise the SSE event shapes produced by the agent loop without
hitting the Anthropic API. They are intentionally about message-shape /
event-sequencing correctness, not LLM quality (that's tested manually
with PS_MOCK_LLM=0 during the Loom recording).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio
import pytest

os.environ["PS_MOCK_LLM"] = "1"

from agent.loop import run_turn  # noqa: E402


async def _drain(history, cart):
    events = []
    async for evt in run_turn(history, cart):
        events.append(evt)
    return events


def _run(history):
    cart: dict[str, int] = {}
    return asyncio.run(_drain(history, cart))


def test_install_query_emits_card_and_steps():
    history = [{"role": "user", "content": "How can I install part number PS11752778?"}]
    events = _run(history)
    cards = [e for e in events if e["type"] == "card"]
    statuses = [e for e in events if e["type"] == "status"]
    texts = [e for e in events if e["type"] == "text_delta"]
    assert any(c["card"]["part_number"] == "PS11752778" for c in cards)
    assert any(s["tool"] == "get_installation_info" for s in statuses)
    assert any("Easy" in t["text"] for t in texts)
    assert events[-1]["type"] == "done"


def test_compatibility_negative_marquee():
    history = [
        {"role": "user", "content": "Tell me about PS11752778."},
        {"role": "assistant", "content": "Here's the door bin info."},
        {"role": "user", "content": "Is this part compatible with my WDT780SAEM1 model?"},
    ]
    events = _run(history)
    cards = [e["card"] for e in events if e["type"] == "card"]
    texts = " ".join(e["text"] for e in events if e["type"] == "text_delta")
    assert any(c.get("compatibility") == "not_compatible" for c in cards)
    assert "not compatible" in texts.lower() or "isn't compatible" in texts.lower()


def test_ice_maker_diagnosis():
    history = [
        {"role": "user", "content": "The ice maker on my Whirlpool fridge is not working. How can I fix it?"},
    ]
    events = _run(history)
    cards = [e["card"]["part_number"] for e in events if e["type"] == "card"]
    texts = " ".join(e["text"] for e in events if e["type"] == "text_delta")
    assert "PS11722152" in cards or "PS11722172" in cards
    assert "unplug" in texts.lower()


def test_oven_deflection_mentions_other_appliances():
    """The mock path is naive — production guard runs Haiku. Here we just
    confirm the mock returns a friendly deflection mentioning PartSelect."""
    history = [{"role": "user", "content": "My oven is broken, what part do I need?"}]
    events = _run(history)
    texts = " ".join(e["text"] for e in events if e["type"] == "text_delta")
    assert "partselect" in texts.lower()
    cards = [e for e in events if e["type"] == "card"]
    assert cards == []
