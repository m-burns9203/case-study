"""Agent tool-calling loop.

Standard Anthropic Messages API pattern: send the conversation + tool schemas;
while stop_reason is `tool_use`, dispatch the requested tools, append the
results as a `user` message, and resume.

We expose it as an async generator that yields event dicts:

  {"type": "status",     "tool": "check_compatibility"}
  {"type": "text_delta", "text": "..."}
  {"type": "cards",      "cards": [...]}
  {"type": "done",       "stop_reason": "end_turn"}

The FastAPI handler turns these into SSE events.
"""

from __future__ import annotations

import os
from typing import Any, AsyncIterator

from anthropic import Anthropic

from agent.prompts import SYSTEM_PROMPT
from tools.registry import TOOL_SCHEMAS, dispatch, extract_cards


MAX_ITERATIONS = int(os.getenv("PS_MAX_TOOL_ITERATIONS", "8"))


async def run_turn(
    history: list[dict[str, Any]],
    cart: dict[str, int],
    *,
    client: Anthropic | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Run one user→assistant turn, yielding stream events.

    `history` ends with the latest user message. Mutates `history` to append
    the assistant turn and any tool-result turns so the caller's session
    state stays in sync.
    """

    if os.getenv("PS_MOCK_LLM") == "1":
        async for evt in _mock_turn(history, cart):
            yield evt
        return

    client = client or Anthropic()
    model = os.getenv("PS_AGENT_MODEL", "claude-sonnet-4-6")

    emitted_card_keys: set[str] = set()  # dedupe across iterations of one turn

    for iteration in range(MAX_ITERATIONS):
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOL_SCHEMAS,
            messages=history,
        )

        # Append the assistant message as-is so subsequent turns reference
        # the tool_use blocks by id.
        assistant_blocks = [
            block.model_dump() for block in resp.content
        ]
        history.append({"role": "assistant", "content": assistant_blocks})

        # Stream any text blocks now (no token streaming in this iteration
        # since we run tool-use in a non-streaming call; the SSE layer can
        # still tokenize for UX).
        for block in assistant_blocks:
            if block.get("type") == "text":
                yield {"type": "text_delta", "text": block.get("text", "")}

        if resp.stop_reason != "tool_use":
            yield {"type": "done", "stop_reason": resp.stop_reason or "end_turn"}
            return

        # Execute tool calls.
        tool_results: list[dict[str, Any]] = []
        for block in assistant_blocks:
            if block.get("type") != "tool_use":
                continue
            tool_name = block["name"]
            tool_args = block.get("input", {}) or {}
            yield {"type": "status", "tool": tool_name}

            result = dispatch(tool_name, tool_args, cart=cart)

            for card in extract_cards(result):
                key = card.get("part_number")
                if not key or key in emitted_card_keys:
                    continue
                emitted_card_keys.add(key)
                yield {"type": "card", "card": card}

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block["id"],
                "content": _stringify_tool_result(result),
            })

        history.append({"role": "user", "content": tool_results})

    # Hit the iteration cap.
    yield {
        "type": "text_delta",
        "text": (
            "I'm having trouble resolving this — let me connect you with a "
            "human agent. Please contact PartSelect customer service for "
            "further help."
        ),
    }
    yield {"type": "done", "stop_reason": "max_iterations"}


def _stringify_tool_result(result: dict[str, Any]) -> str:
    """Anthropic tool_result content can be a string. JSON is fine."""
    import json
    return json.dumps(result, ensure_ascii=False)


# ---- Mock for offline UI development -------------------------------------

async def _mock_turn(history: list[dict[str, Any]], cart: dict[str, int]):
    """Deterministic canned replies so SSE/UI can be tested without an API key.

    Recognizes a small set of intent keywords and exercises the cards and
    status events end-to-end.
    """
    import json

    last_user = ""
    for turn in reversed(history):
        if turn["role"] == "user":
            content = turn["content"]
            if isinstance(content, str):
                last_user = content
            elif isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "text":
                        last_user = b["text"]
                        break
            break

    low = last_user.lower()

    # Detect add-to-cart intents (the UI sends "Add PS… to my cart." when the
    # user clicks the Add button on a product card). Run the tool so the cart
    # drawer state actually updates.
    import re
    add_match = re.search(r"add\s+(ps\w+|wp\w+|w\d{8,})\s+to\s+my\s+cart", low)
    view_cart = "view" in low and "cart" in low and "what" in low or "show me my cart" in low
    if add_match:
        ps = add_match.group(1).upper()
        yield {"type": "status", "tool": "manage_cart"}
        result = dispatch("manage_cart", {"action": "add", "part_number": ps}, cart=cart)
        if result.get("status") == "ok":
            item_count = result.get("item_count", 0)
            subtotal = result.get("subtotal_usd", 0.0)
            yield {
                "type": "text_delta",
                "text": (
                    f"Added **{ps}** to your cart. You now have "
                    f"{item_count} item{'s' if item_count != 1 else ''} "
                    f"totaling ${subtotal:.2f}."
                ),
            }
        else:
            yield {
                "type": "text_delta",
                "text": result.get("message", "Sorry, I couldn't add that."),
            }
        yield {"type": "done", "stop_reason": "end_turn"}
        return

    if view_cart:
        yield {"type": "status", "tool": "manage_cart"}
        result = dispatch("manage_cart", {"action": "view"}, cart=cart)
        items = result.get("items", [])
        if not items:
            yield {"type": "text_delta", "text": "Your cart is empty."}
        else:
            lines = ["Your cart:"]
            for it in items:
                lines.append(
                    f"- **{it['name']}** ({it['part_number']}) × {it['quantity']} — ${it['line_total_usd']:.2f}"
                )
            lines.append(f"\n**Subtotal:** ${result['subtotal_usd']:.2f}")
            yield {"type": "text_delta", "text": "\n".join(lines)}
        yield {"type": "done", "stop_reason": "end_turn"}
        return

    def emit_card(ps: str, compat: str | None = None, model: str | None = None):
        result = dispatch("get_part_details", {"part_number": ps}, cart=cart)
        if result.get("status") != "found":
            return None
        card = dict(result["card"])
        if compat:
            card["compatibility"] = compat
        if model:
            card["compatibility_model"] = model
        return card

    if "ps11752778" in low and "compatible" not in low and "wdt" not in low:
        yield {"type": "status", "tool": "get_part_details"}
        card = emit_card("PS11752778")
        if card:
            yield {"type": "card", "card": card}
        yield {"type": "status", "tool": "get_installation_info"}
        yield {
            "type": "text_delta",
            "text": (
                "**Refrigerator Door Shelf Bin (PS11752778)** — Difficulty: "
                "Easy. Estimated time: under 15 minutes.\n\n"
                "1. Open the refrigerator door fully.\n"
                "2. Lift the old door bin straight up off the rail tabs.\n"
                "3. Align the new bin's hooks with the door rail.\n"
                "4. Press down firmly until the bin snaps into place.\n"
                "5. Test by gently tugging the bin to confirm it's seated.\n\n"
                "An installation video is on the product page."
            ),
        }
        yield {"type": "done", "stop_reason": "end_turn"}
        return

    if "wdt780saem1" in low and ("this part" in low or "compatible" in low):
        yield {"type": "status", "tool": "check_compatibility"}
        card = emit_card("PS11752778", compat="not_compatible", model="WDT780SAEM1")
        if card:
            yield {"type": "card", "card": card}
        yield {
            "type": "text_delta",
            "text": (
                "**No** — the Refrigerator Door Shelf Bin (PS11752778) isn't "
                "compatible with your WDT780SAEM1. That model is a Whirlpool "
                "*dishwasher*, and this bin is a refrigerator part. If you "
                "let me know which dishwasher part you're after, I can check "
                "compatibility with the WDT780SAEM1."
            ),
        }
        yield {"type": "done", "stop_reason": "end_turn"}
        return

    if "ice maker" in low:
        yield {"type": "status", "tool": "diagnose_issue"}
        for ps in ("PS11722172", "PS11738201", "PS734935", "PS11722152"):
            card = emit_card(ps)
            if card:
                yield {"type": "card", "card": card}
        yield {
            "type": "text_delta",
            "text": (
                "Let's troubleshoot in order — safety first: unplug the "
                "refrigerator before any inspection beyond the bail arm.\n\n"
                "1. **Bail arm** — check that the wire arm on the ice maker "
                "is down (ON), not up.\n"
                "2. **Water supply** — confirm the saddle valve behind the "
                "fridge is open and the line isn't kinked.\n"
                "3. **Water filter** — if it's older than 6 months, replace "
                "it (a clogged filter chokes ice production).\n"
                "4. **Water inlet valve** — listen for the fill cycle; no "
                "fill plus slow water dispenser suggests the valve.\n"
                "5. **Optic boards** — on side-by-side models, a blinking "
                "LED on the receiver board means the optics failed.\n"
                "6. **Ice maker assembly** — if everything upstream checks "
                "out, the assembly itself is the next replacement.\n\n"
                "What's your fridge's model number? I can narrow this down "
                "and confirm which parts fit."
            ),
        }
        yield {"type": "done", "stop_reason": "end_turn"}
        return

    if any(k in low for k in ("oven", "microwave", "washer", "dryer")):
        yield {
            "type": "text_delta",
            "text": (
                "PartSelect carries those parts too, but this assistant "
                "currently handles refrigerator and dishwasher parts only. "
                "You'll find what you need at partselect.com."
            ),
        }
        yield {"type": "done", "stop_reason": "end_turn"}
        return

    yield {
        "type": "text_delta",
        "text": (
            "I'm in mock mode — set `PS_MOCK_LLM=0` and an `ANTHROPIC_API_KEY` "
            "to run the real agent. Try one of the suggested prompts to see "
            "the canned demo flows."
        ),
    }
    yield {"type": "done", "stop_reason": "end_turn"}
