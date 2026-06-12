"""Anthropic tool schemas + dispatch table.

Adding a tool: append a schema entry + dispatch entry. Two-line change.
Each tool function is a pure call against the data layer; the dispatcher
handles cart state because the cart is per-session.
"""

from __future__ import annotations

from typing import Any, Callable

from tools import cart as cart_tool
from tools import compatibility, diagnosis, orders, parts


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "search_parts",
        "description": (
            "Search the PartSelect catalog for refrigerator and dishwasher parts. "
            "Hybrid search: exact part-number / manufacturer-part-number match "
            "first, then semantic search over names, descriptions, and symptoms. "
            "Use when the user describes a part, a symptom, or a need without a "
            "specific part number."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Natural-language query, e.g. 'whirlpool fridge ice "
                        "maker' or 'dishwasher upper rack wheel'."
                    ),
                },
                "appliance_type": {
                    "type": "string",
                    "enum": ["refrigerator", "dishwasher", "any"],
                },
                "brand": {"type": "string", "description": "Optional brand filter."},
                "max_results": {"type": "integer", "default": 5},
            },
            "required": ["query", "appliance_type"],
        },
    },
    {
        "name": "get_part_details",
        "description": (
            "Get full details for a specific part by PartSelect number (PS...) "
            "or manufacturer part number: price, stock, description, compatible "
            "models, install info, product URL. Always use before making claims "
            "about a specific part."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"part_number": {"type": "string"}},
            "required": ["part_number"],
        },
    },
    {
        "name": "check_compatibility",
        "description": (
            "Deterministically check whether a part is compatible with a "
            "specific appliance model number. Returns one of four verdicts: "
            "compatible, not_compatible, unknown_model, unknown_part. NEVER "
            "assert compatibility without calling this tool."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "part_number": {"type": "string"},
                "model_number": {"type": "string"},
            },
            "required": ["part_number", "model_number"],
        },
    },
    {
        "name": "diagnose_issue",
        "description": (
            "Given an appliance type and symptom description, return a ranked "
            "troubleshooting guide: likely causes, diagnostic steps the customer "
            "can perform, and candidate replacement parts per cause. Use for any "
            "'X is not working / broken / leaking' query."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "appliance_type": {
                    "type": "string",
                    "enum": ["refrigerator", "dishwasher"],
                },
                "brand": {"type": "string"},
                "symptom": {"type": "string"},
            },
            "required": ["appliance_type", "symptom"],
        },
    },
    {
        "name": "get_installation_info",
        "description": (
            "Get installation guidance for a specific part: difficulty, "
            "estimated time, summarized steps, video link. Use for any 'how do "
            "I install/replace' query once the part is identified."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"part_number": {"type": "string"}},
            "required": ["part_number"],
        },
    },
    {
        "name": "get_order_status",
        "description": (
            "Look up the status of a customer order by order ID (mock data). "
            "Returns status, items, shipping ETA, tracking number."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "manage_cart",
        "description": (
            "Add a part to the session cart, remove one, or view the cart "
            "(mock checkout). Quantity defaults to 1."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["add", "remove", "view"]},
                "part_number": {"type": "string"},
                "quantity": {"type": "integer", "default": 1},
            },
            "required": ["action"],
        },
    },
]


def dispatch(name: str, args: dict[str, Any], *, cart: dict[str, int]) -> dict[str, Any]:
    """Route a tool_use block to the matching implementation.

    `cart` is mutated in place for add/remove actions so per-session state
    persists across the agent loop iterations.
    """
    if name == "search_parts":
        return parts.search_parts(**args)
    if name == "get_part_details":
        return parts.get_part_details(**args)
    if name == "check_compatibility":
        return compatibility.check_compatibility(**args)
    if name == "diagnose_issue":
        return diagnosis.diagnose_issue(**args)
    if name == "get_installation_info":
        return parts.get_installation_info(**args)
    if name == "get_order_status":
        return orders.get_order_status(**args)
    if name == "manage_cart":
        return cart_tool.manage_cart(cart=cart, **args)
    return {"status": "error", "message": f"Unknown tool: {name!r}"}


# ---- Card extraction ------------------------------------------------------

def extract_cards(tool_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Pull card-renderable parts out of a tool result.

    Single source of truth for the cards SSE event. Search and diagnose
    embed multiple cards; details/compat embed one. Cart actions don't emit
    cards (the cart drawer has its own UI).
    """
    cards: list[dict[str, Any]] = []
    if "card" in tool_result and isinstance(tool_result["card"], dict):
        cards.append(tool_result["card"])
    if "results" in tool_result:  # search_parts
        for r in tool_result["results"]:
            cards.append({k: v for k, v in r.items() if k not in ("score", "match")})
    if "likely_causes" in tool_result:  # diagnose_issue
        for cause in tool_result["likely_causes"]:
            for c in cause.get("candidate_parts", []):
                cards.append(c)
    return cards
