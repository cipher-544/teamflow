# scripts/fix_categories.py
# Some orders (ORD-1016 to ORD-1020, and a few more) have "category" only inside
# items, not at the top like ORD-1001. get_order then looks "incomplete" and the
# agents answer ask_info. This copies the first item's category to the top.
# Run from the repo root:   python scripts/fix_categories.py
import json
from pathlib import Path

path = Path("data/orders.json")
orders = json.loads(path.read_text(encoding="utf-8"))
for oid, o in orders.items():
    if not o.get("category"):
        cat = next((it.get("category") for it in o.get("items", []) if it.get("category")), None)
        if cat:
            o["category"] = cat
            print("fixed", oid, "->", cat)
        else:
            print("STILL MISSING", oid, "(no category in items either, ask Nabh)")
path.write_text(json.dumps(orders, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("saved data/orders.json")