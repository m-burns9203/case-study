"""Order lookup (mock)."""

from __future__ import annotations

from typing import Any

from data.db import store


def get_order_status(order_id: str) -> dict[str, Any]:
    s = store()
    oid = (order_id or "").strip().upper()
    order = s.orders_by_id.get(oid)
    if not order:
        return {
            "status": "not_found",
            "order_id": order_id,
            "message": (
                "I don't have an order with that ID. Please double-check the "
                "order number from your confirmation email."
            ),
        }
    return {"status": "found", "order": order}
