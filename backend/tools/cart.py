"""Session-scoped cart (mock checkout).

State lives in the AgentSession passed in by the dispatcher — keeps tools
pure-functional from the data layer's perspective.
"""

from __future__ import annotations

from typing import Any

from data.db import store


def manage_cart(
    action: str,
    part_number: str | None = None,
    quantity: int = 1,
    *,
    cart: dict[str, int] | None = None,
) -> dict[str, Any]:
    cart = cart if cart is not None else {}
    action = (action or "").lower().strip()
    s = store()

    if action == "view":
        return _summary(cart)

    if action not in ("add", "remove"):
        return {"status": "error", "message": f"Unknown action: {action!r}"}

    if not part_number:
        return {"status": "error", "message": "part_number is required for add/remove"}

    part = s.get_part(part_number)
    if not part:
        return {
            "status": "error",
            "message": f"I don't have {part_number} in the catalog, so I can't add it.",
        }

    canonical = part["part_number"]
    qty = max(1, int(quantity or 1))

    if action == "add":
        cart[canonical] = cart.get(canonical, 0) + qty
    else:  # remove
        if canonical not in cart:
            return {"status": "noop", "message": f"{canonical} wasn't in your cart."}
        cart[canonical] -= qty
        if cart[canonical] <= 0:
            del cart[canonical]

    summary = _summary(cart)
    summary["action"] = action
    return summary


def _summary(cart: dict[str, int]) -> dict[str, Any]:
    s = store()
    items_out = []
    subtotal = 0.0
    for ps, qty in cart.items():
        p = s.parts_by_ps.get(ps.upper())
        if not p:
            continue
        line = round(p["price_usd"] * qty, 2)
        subtotal = round(subtotal + line, 2)
        items_out.append({
            "part_number": p["part_number"],
            "name": p["name"],
            "unit_price_usd": p["price_usd"],
            "quantity": qty,
            "line_total_usd": line,
        })
    return {
        "status": "ok",
        "items": items_out,
        "item_count": sum(cart.values()),
        "subtotal_usd": subtotal,
    }
