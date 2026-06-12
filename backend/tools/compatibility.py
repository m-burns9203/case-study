"""Deterministic compatibility check.

This is the single most important hallucination guard in the system. The
agent's system prompt forbids asserting compatibility without calling this
tool. The tool itself is a pure lookup against the curated dataset — never
an LLM judgment.

Returns one of four explicit verdicts so the agent can fail honestly:

- compatible      : the (part, model) pair is in the dataset
- not_compatible  : the part is known AND the model is known, but the pair is not in the dataset
- unknown_model   : we don't have data on the model number
- unknown_part    : we don't have the part in the catalog
"""

from __future__ import annotations

from typing import Any

from data.db import store


def check_compatibility(part_number: str, model_number: str) -> dict[str, Any]:
    s = store()
    pn = (part_number or "").strip().upper()
    mn = (model_number or "").strip().upper()

    part = s.parts_by_ps.get(pn) or s.parts_by_mpn.get(pn)
    if not part:
        return {
            "verdict": "unknown_part",
            "part_number": part_number,
            "model_number": model_number,
            "explanation": (
                "I don't have that part in my catalog. Please double-check "
                "the part number — it usually starts with PS."
            ),
        }

    canonical_ps = part["part_number"].upper()

    if mn not in s.known_models:
        return {
            "verdict": "unknown_model",
            "part_number": canonical_ps,
            "model_number": model_number,
            "explanation": (
                "I don't have data on that model. Please double-check the "
                "model number. You can find it on a sticker inside the "
                "refrigerator on the side wall, or along the inner edge of "
                "the dishwasher door."
            ),
        }

    is_compat = s.compat_index.get((canonical_ps, mn), False)
    return {
        "verdict": "compatible" if is_compat else "not_compatible",
        "part_number": canonical_ps,
        "part_name": part["name"],
        "part_appliance_type": part["appliance_type"],
        "model_number": mn,
        "card": {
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
            "compatibility": "compatible" if is_compat else "not_compatible",
            "compatibility_model": mn,
        },
    }
