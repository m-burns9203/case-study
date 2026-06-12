"""Deterministic tool tests — no LLM in the loop."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import cart as cart_tool  # noqa: E402
from tools import compatibility, diagnosis, orders, parts  # noqa: E402


def test_get_part_details_by_ps_number():
    out = parts.get_part_details("PS11752778")
    assert out["status"] == "found"
    assert out["part"]["manufacturer_part_number"] == "WPW10321304"
    assert out["card"]["price_usd"] > 0


def test_get_part_details_by_mpn():
    out = parts.get_part_details("WPW10321304")
    assert out["status"] == "found"
    assert out["part"]["part_number"] == "PS11752778"


def test_get_part_details_not_found():
    out = parts.get_part_details("PS99999999")
    assert out["status"] == "not_found"


def test_check_compat_unknown_part():
    out = compatibility.check_compatibility("PS99999999", "WDT780SAEM1")
    assert out["verdict"] == "unknown_part"


def test_check_compat_unknown_model():
    out = compatibility.check_compatibility("PS11752778", "ZZNOTREAL00")
    assert out["verdict"] == "unknown_model"


def test_check_compat_not_compatible_marquee_demo():
    # PS11752778 is a refrigerator part; WDT780SAEM1 is a dishwasher.
    out = compatibility.check_compatibility("PS11752778", "WDT780SAEM1")
    assert out["verdict"] == "not_compatible"
    assert out["card"]["compatibility"] == "not_compatible"


def test_check_compat_compatible():
    out = compatibility.check_compatibility("PS11752778", "WRS325FDAM04")
    assert out["verdict"] == "compatible"
    assert out["card"]["compatibility"] == "compatible"


def test_search_parts_exact_id():
    out = parts.search_parts("PS11752778", "refrigerator")
    assert out["results"]
    assert out["results"][0]["part_number"] == "PS11752778"
    assert out["results"][0]["match"] == "exact"


def test_search_parts_semantic():
    out = parts.search_parts("ice maker not making ice", "refrigerator", max_results=4)
    part_numbers = [r["part_number"] for r in out["results"]]
    assert "PS11722152" in part_numbers or "PS11738201" in part_numbers


def test_search_parts_appliance_filter():
    out = parts.search_parts("door bin", "dishwasher")
    for r in out["results"]:
        assert r["appliance_type"] == "dishwasher"


def test_diagnose_ice_maker():
    out = diagnosis.diagnose_issue("refrigerator", "ice maker not working", "Whirlpool")
    assert out["status"] == "found"
    assert out["matched_guide_id"] == "fridge-ice-maker-not-working"
    candidates = {
        c["part_number"]
        for cause in out["likely_causes"]
        for c in cause["candidate_parts"]
    }
    assert "PS11722152" in candidates


def test_diagnose_dishwasher_not_draining():
    out = diagnosis.diagnose_issue("dishwasher", "standing water at the bottom")
    assert out["status"] == "found"
    assert "drain" in out["matched_guide_id"].lower() or "drain" in out["symptom"].lower()


def test_diagnose_out_of_scope_appliance():
    out = diagnosis.diagnose_issue("oven", "not heating")
    assert out["status"] == "out_of_scope"


def test_order_lookup():
    out = orders.get_order_status("PS-48201")
    assert out["status"] == "found"
    assert out["order"]["tracking_number"]


def test_order_not_found():
    out = orders.get_order_status("PS-99999")
    assert out["status"] == "not_found"


def test_cart_add_view_remove():
    cart: dict[str, int] = {}
    assert cart_tool.manage_cart("add", "PS11752778", cart=cart)["item_count"] == 1
    view = cart_tool.manage_cart("view", cart=cart)
    assert view["item_count"] == 1
    assert view["subtotal_usd"] == 36.18
    after = cart_tool.manage_cart("remove", "PS11752778", cart=cart)
    assert after["item_count"] == 0
    assert after["subtotal_usd"] == 0.0


def test_cart_add_unknown_part():
    cart: dict[str, int] = {}
    out = cart_tool.manage_cart("add", "PS99999999", cart=cart)
    assert out["status"] == "error"
