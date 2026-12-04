import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

ORDERS = {
    "ORD-1011": {"customer_id": "C-511", "order_date": "2026-11-18", "notes": "",
                 "items": [
                     {"sku": "SKU-CASE-11", "name": "Phone Case", "category": "accessories", "price": 599},
                     {"sku": "SKU-GUARD-11", "name": "Screen Guard", "category": "accessories", "price": 349}]},
    "ORD-1012": {"customer_id": "C-512", "order_date": "2026-11-20", "notes": "",
                 "items": [{"sku": "SKU-EARB-12", "name": "Wireless Earbuds", "category": "electronics", "price": 1999}]},
    "ORD-1013": {"customer_id": "C-513", "order_date": "2026-11-01", "notes": "",
                 "items": [{"sku": "SKU-TSHT-13", "name": "Cotton T-Shirt (Size M)", "category": "apparel", "price": 699}]},
    "ORD-1014": {"customer_id": "C-514", "order_date": "2026-11-25", "notes": "",
                 "items": [{"sku": "SKU-MUG-14", "name": "Ceramic Mug Set", "category": "home", "price": 849}]},
    "ORD-1015": {"customer_id": "C-515", "order_date": "2026-10-20", "notes": "",
                 "items": [{"sku": "SKU-KETL-15", "name": "Electric Kettle", "category": "home", "price": 1599}]},
}

SHIPMENTS = {
    "ORD-1011": {"status": "delivered", "carrier": "BlueDart", "delivered_date": "2026-11-24", "last_update": "2026-11-24", "delivery_note": "Signed by customer"},
    "ORD-1012": {"status": "delivered", "carrier": "Delhivery", "delivered_date": "2026-11-23", "last_update": "2026-11-23", "delivery_note": "Signed by customer"},
    "ORD-1013": {"status": "delivered", "carrier": "Ekart", "delivered_date": "2026-11-08", "last_update": "2026-11-08", "delivery_note": "Signed by customer"},
    "ORD-1014": {"status": "in_transit", "carrier": "BlueDart", "delivered_date": None, "last_update": "2026-11-27", "delivery_note": "Arrived at regional hub"},
    "ORD-1015": {"status": "delivered", "carrier": "Delhivery", "delivered_date": "2026-10-28", "last_update": "2026-10-28", "delivery_note": "Signed by customer"},
}

INVENTORY = {
    "SKU-CASE-11": {"units_in_stock": 100, "restock_date": None},
    "SKU-GUARD-11": {"units_in_stock": 150, "restock_date": None},
    "SKU-EARB-12": {"units_in_stock": 20, "restock_date": None},
    "SKU-TSHT-13": {"units_in_stock": 35, "restock_date": None},
    "SKU-MUG-14": {"units_in_stock": 18, "restock_date": None},
    "SKU-KETL-15": {"units_in_stock": 22, "restock_date": None},
}

PAYMENTS = {
    "ORD-1011": {"amount_paid": 948, "status": "completed", "refund_history": []},
    "ORD-1012": {"amount_paid": 0, "status": "pending", "refund_history": []},
    "ORD-1013": {"amount_paid": 699, "status": "completed", "refund_history": []},
    "ORD-1014": {"amount_paid": 849, "status": "completed", "refund_history": []},
    "ORD-1015": {"amount_paid": 1599, "status": "completed", "refund_history": []},
}

CASES = [
    {"case_id": "CASE-011", "order_id": "ORD-1011",
     "customer_message": "The phone case in my order is cracked, but the screen guard is fine. Please refund only the case.",
     "expected_resolution": "partial_refund", "difficulty": "medium",
     "tags": ["partial_refund", "multi_item_order", "damaged_item"],
     "why": "Damage reported 4 days after delivery (inside the 30-day window). Only one of two items is affected, so refund only the case (599 of 948)."},
    {"case_id": "CASE-012", "order_id": "ORD-1012",
     "customer_message": "My earbuds are defective. I want a refund.",
     "expected_resolution": "escalate_to_human", "difficulty": "hard",
     "tags": ["payment_pending", "payment_conflict"],
     "why": "Defect is valid and in window, but the payment status is 'pending' with 0 collected, so there is no money to refund safely. A human should resolve it. CONFIRM THIS LABEL WITH THE TEAM."},
    {"case_id": "CASE-013", "order_id": "ORD-1013",
     "customer_message": "I ordered size M but received size XL. Please send the right size.",
     "expected_resolution": "replacement", "difficulty": "simple",
     "tags": ["wrong_item", "replacement_in_stock"],
     "why": "Wrong item, delivered 20 days ago (inside the 30-day window), and the correct item is in stock."},
    {"case_id": "CASE-014", "order_id": "ORD-1014",
     "customer_message": "Where is my stuff?",
     "expected_resolution": "escalate_to_human", "difficulty": "hard",
     "tags": ["vague_message", "in_transit", "ambiguous_request"],
     "why": "The message does not state a complaint. The order is in transit and not late, so no refund or replacement is justified, and the reason is unclear. CONFIRM THIS LABEL WITH THE TEAM."},
    {"case_id": "CASE-015", "order_id": "ORD-1015",
     "customer_message": "The kettle stopped heating. I want a refund.",
     "expected_resolution": "reject_request", "difficulty": "medium",
     "tags": ["boundary_case", "defect_window_expired"],
     "why": "Delivered 31 days ago, one day past the 30-day defect window (rule R1)."},
]


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return json.load(f)


def save(name, obj):
    with open(DATA / name, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main():
    orders = load("orders.json"); orders.update(ORDERS); save("orders.json", orders)
    ships = load("shipments.json"); ships.update(SHIPMENTS); save("shipments.json", ships)
    inv = load("inventory.json"); inv.update(INVENTORY); save("inventory.json", inv)
    pays = load("payments.json"); pays.update(PAYMENTS); save("payments.json", pays)

    cases = load("cases.json")
    new_ids = {c["case_id"] for c in CASES}
    cases = [c for c in cases if c["case_id"] not in new_ids] + CASES
    cases.sort(key=lambda c: c["case_id"])
    save("cases.json", cases)

    orders, ships = load("orders.json"), load("shipments.json")
    inv, pays = load("inventory.json"), load("payments.json")
    problems = []
    for c in cases:
        oid = c["order_id"]
        for label, table in (("orders", orders), ("shipments", ships), ("payments", pays)):
            if oid not in table:
                problems.append(f"{c['case_id']}: {oid} missing in {label}.json")
        for item in orders.get(oid, {}).get("items", []):
            if item["sku"] not in inv:
                problems.append(f"{c['case_id']}: {item['sku']} missing in inventory.json")
    print(f"{len(cases)} cases saved.")
    print("All files consistent." if not problems else "\n".join(problems))


if __name__ == "__main__":
    main()