from tools.faults import set_fault, clear_faults
from graph.run import run


def case():
    return {"case_id": "F", "complaint": "My headphones arrived broken",
            "order_id": "ORD-1001", "outputs": [], "tool_calls": [], "errors": []}


TESTS = [
    ("get_shipment_status", "incomplete"),
    ("get_payment_record", "timeout"),
    ("check_inventory", "server_error"),
    ("get_order", "incomplete"),
]

for tool, fault in TESTS:
    clear_faults()
    set_fault(tool, fault)
    r = run(case(), "hybrid")
    rec = r["recommendation"]
    print(tool, fault, "->", rec.decision, "|", rec.reason, "| verified:", r["verified"])
clear_faults()