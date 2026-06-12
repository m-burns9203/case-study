"""Symptom → ranked causes → candidate parts.

Resolves a symptom string to the closest matching guide via TF-IDF over
the symptom-guide corpus, then enriches each cause with full card payloads
for the recommended candidate parts.
"""

from __future__ import annotations

from typing import Any

from data.db import store


def diagnose_issue(
    appliance_type: str,
    symptom: str,
    brand: str | None = None,
) -> dict[str, Any]:
    s = store()
    appliance_type = appliance_type.lower()
    if appliance_type not in ("refrigerator", "dishwasher"):
        return {
            "status": "out_of_scope",
            "message": (
                "I only diagnose refrigerator and dishwasher symptoms here."
            ),
        }

    # Search restricted to guide documents.
    hits = s.search.query(
        symptom, kind="guide", appliance_type=appliance_type, max_results=3,
    )
    if not hits:
        return {"status": "no_match", "symptom": symptom}

    top = hits[0]["record"]
    causes_out: list[dict[str, Any]] = []
    for cause in top["likely_causes"]:
        part_cards = []
        for ps in cause.get("candidate_parts", []):
            p = s.parts_by_ps.get(ps.upper())
            if not p:
                continue
            part_cards.append({
                "part_number": p["part_number"],
                "manufacturer_part_number": p["manufacturer_part_number"],
                "name": p["name"],
                "brand": p["brand"],
                "appliance_type": p["appliance_type"],
                "price_usd": p["price_usd"],
                "in_stock": p["in_stock"],
                "image_url": p["image_url"],
                "product_url": p["product_url"],
                "install_difficulty": p.get("install_difficulty"),
            })
        causes_out.append({
            "cause": cause["cause"],
            "diagnostic_steps": cause["diagnostic_steps"],
            "candidate_parts": part_cards,
        })

    return {
        "status": "found",
        "matched_guide_id": top["id"],
        "symptom": top["symptom"],
        "appliance_type": top["appliance_type"],
        "brand_hint": brand,
        "safety_note": top.get("safety_note"),
        "likely_causes": causes_out,
    }
