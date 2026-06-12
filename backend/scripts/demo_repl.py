"""CLI demo: runs each canonical query through the agent loop and prints events.

Usage:
    python scripts/demo_repl.py                # mock mode (no API key required)
    PS_MOCK_LLM=0 python scripts/demo_repl.py  # live mode (requires ANTHROPIC_API_KEY)
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.loop import run_turn


SCENARIOS = [
    [
        ("user", "How can I install part number PS11752778?"),
    ],
    [
        ("user", "Tell me about part PS11752778."),
        ("assistant", "Here's the bin info."),
        ("user", "Is this part compatible with my WDT780SAEM1 model?"),
    ],
    [
        ("user", "The ice maker on my Whirlpool fridge is not working. How can I fix it?"),
    ],
    [
        ("user", "My oven is broken — what part do I need?"),
    ],
]


def _color(code: str, text: str) -> str:
    if not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


async def _run_one(history_tuples):
    history = [{"role": r, "content": c} for r, c in history_tuples]
    cart: dict[str, int] = {}
    print(_color("1;36", "── USER ──"))
    print(history_tuples[-1][1])
    print()
    print(_color("1;32", "── AGENT EVENTS ──"))
    async for evt in run_turn(history, cart):
        t = evt["type"]
        if t == "status":
            print(_color("33", f"  [tool] {evt['tool']}…"))
        elif t == "card":
            c = evt["card"]
            compat = c.get("compatibility")
            tag = f" [{compat}]" if compat else ""
            print(
                _color("35", f"  [card] {c['part_number']} — {c['name']} (${c['price_usd']:.2f}){tag}")
            )
        elif t == "text_delta":
            print(evt["text"], end="")
        elif t == "done":
            print()
            print(_color("90", f"  [done] {evt.get('stop_reason')}"))
        else:
            print(_color("90", f"  [{t}] {evt}"))
    print()
    print("─" * 60)
    print()


async def main():
    mode = "MOCK" if os.getenv("PS_MOCK_LLM", "1") == "1" else "LIVE"
    print(_color("1;37", f"PartSelect agent demo — {mode} mode"))
    print()
    for s in SCENARIOS:
        await _run_one(s)


if __name__ == "__main__":
    asyncio.run(main())
