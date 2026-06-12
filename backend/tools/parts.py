"""Part lookup and search tools.

Each function returns a JSON-serializable dict. Card-renderable parts include
a `card` field so the frontend can dedupe and display product cards without
a second lookup.
"""

from __future__ import annotations

from typing import Any

from data.db import store


def _to_card(part: dict[str, Any], compatibility: str | None = None) -> dict[str, Any]:
    """Subset of a part record that the frontend renders as a product card."""
    return {
        "part_number": part["part_number"],
        "manufacturer_part_number": part["manufacturer_part_number"],
        "name": part["name"],
        "brand": part["brand"],
        "appliance_type": part["appliance_type"],
        "price_usd": part["price_usd"],
        "in_stock": part["in_stock"],
        "image_url": part["image_url"],
        "product_url": part["product_url"],
        "install_difficulty": part.get("install_difficulty"),
        "compatibility": compatibility,  # None | "compatible" | "not_compatible" | "unknown"
    }


def search_parts(
    query: str,
    appliance_type: str = "any",
    brand: str | None = None,
    max_results: int = 5,
) -> dict[str, Any]:
    """Hybrid search: exact PS/MPN match first, then semantic over the catalog."""
    s = store()
    query = (query or "").strip()
    if not query:
        return {"query": query, "results": []}

    results: list[dict[str, Any]] = []

    # Exact identifier match (PS or MPN).
    hit = s.get_part(query)
    if hit and (appliance_type in (None, "any") or hit["appliance_type"] == appliance_type):
        results.append({"score": 1.0, "match": "exact", **_to_card(hit)})

    # Semantic search.
    seen = {r["part_number"] for r in results}
    for h in s.search.query(
        query, kind="part", appliance_type=appliance_type, brand=brand,
        max_results=max_results,
    ):
        rec = h["record"]
        if rec["part_number"] in seen:
            continue
        results.append({"score": h["score"], "match": "semantic", **_to_card(rec)})
        if len(results) >= max_results:
            break

    return {"query": query, "results": results}


def get_part_details(part_number: str) -> dict[str, Any]:
    """Full record by PartSelect number OR manufacturer part number."""
    s = store()
    part = s.get_part(part_number)
    if not part:
        return {"status": "not_found", "part_number": part_number}
    return {
        "status": "found",
        "part": part,
        "card": _to_card(part),
    }


def get_installation_info(part_number: str) -> dict[str, Any]:
    s = store()
    part = s.get_part(part_number)
    if not part:
        return {"status": "not_found", "part_number": part_number}
    return {
        "status": "found",
        "part_number": part["part_number"],
        "name": part["name"],
        "difficulty": part.get("install_difficulty"),
        "time_estimate": part.get("install_time_estimate"),
        "steps_summary": part.get("install_steps_summary"),
        "video_url": part.get("install_video_url"),
        "card": _to_card(part),
    }
