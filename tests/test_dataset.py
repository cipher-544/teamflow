import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
ALLOWED = {"full_refund", "partial_refund", "replacement",
           "reship", "reject_request", "escalate_to_human"}
TOOLS = {"get_order", "get_shipment_status", "check_return_policy",
         "check_inventory", "get_payment_record"}
FAULTS = {"timeout", "server_error", "incomplete"}
DIFFICULTY = {"simple", "medium", "hard"}
REQUIRED = ("case_id", "order_id", "customer_message", "expected_resolution",
            "difficulty", "tags", "why")


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return json.load(f)


def test_every_case_is_complete_and_consistent():
    cases = load("cases.json")
    orders, ships = load("orders.json"), load("shipments.json")
    inv, pays = load("inventory.json"), load("payments.json")

    ids = [c["case_id"] for c in cases]
    assert len(ids) == len(set(ids)), "duplicate case_id"

    for c in cases:
        for key in REQUIRED:
            other = {"customer_message": "complaint", "expected_resolution":"key"}.get(key)
            assert key in c or other in c, f"{c.get('case_id')} is missing '{key}'"
        assert c["expected_resolution"] in ALLOWED, c["case_id"]
        assert c["difficulty"] in DIFFICULTY, c["case_id"]
        oid = c["order_id"]
        assert oid in orders and oid in ships and oid in pays, f"{c['case_id']}: data missing"
        for item in orders[oid]["items"]:
            assert item["sku"] in inv, f"{c['case_id']}: {item['sku']} not in inventory"
        for tool, fault in c.get("faults", {}).items():
            assert tool in TOOLS and fault in FAULTS, f"{c['case_id']}: bad fault"


def test_at_least_20_cases():
    assert len(load("cases.json")) >= 20