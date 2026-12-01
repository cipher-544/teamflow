NON_RECEIPT_WORDS = ["never arrived", "not received", "didn't receive", "did not receive",
                     "never received", "didn't arrive", "missing"]


def apply_conflict_rules(rec, shipping=None, tool_errors=None, complaint=""):
    notes = []
    claims_non_receipt = any(w in complaint.lower() for w in NON_RECEIPT_WORDS)
    if shipping and claims_non_receipt and shipping.delivery_status == "delivered":
        notes.append("Carrier says delivered but customer says not received")
        rec.resolution = "escalate"
    if tool_errors:
        notes.append("Tool errors: " + ", ".join(tool_errors))
        rec.confidence = min(rec.confidence, 0.5)
    if rec.confidence < 0.5:
        rec.resolution = "escalate"
    rec.unresolved_conditions.extend(notes)
    return rec