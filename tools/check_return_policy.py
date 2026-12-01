from tools._data import ok, err
from tools.faults import faultable

VALID_REASONS = {"damaged", "defective", "wrong_item", "change_of_mind", "not_received"}


@faultable("check_return_policy")
def check_return_policy(item_category: str, days_since_delivery, reason: str) -> dict:
    if reason not in VALID_REASONS:
        return err("invalid_input", f"Unknown reason '{reason}'")

    # R3: customer says the order never arrived
    if reason == "not_received":
        if days_since_delivery is None:
            return ok({"decision": "eligible", "rule": "R3: undelivered or lost orders are eligible for reship or refund"})
        return ok({"decision": "needs_review", "rule": "R4: marked delivered but customer disputes it, so investigate"})

    if days_since_delivery is None:
        return err("invalid_input", "days_since_delivery is required for this reason")

    # R1: damaged, defective or wrong item: 30-day window
    if reason in {"damaged", "defective", "wrong_item"}:
        if days_since_delivery <= 30:
            return ok({"decision": "eligible", "rule": "R1: defects are covered within 30 days of delivery"})
        return ok({"decision": "not_eligible", "rule": "R1: the 30-day defect window has passed"})

    # R2: change of mind: 7-day window
    if days_since_delivery <= 7:
        return ok({"decision": "eligible", "rule": "R2: change-of-mind returns are allowed within 7 days"})
    return ok({"decision": "not_eligible", "rule": "R2: the 7-day change-of-mind window has passed"})