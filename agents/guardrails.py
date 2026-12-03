def grounding_flags(r: dict) -> list:
    """Return a list of suspicious things in one agent result."""
    outs = {t["tool"]: t["output"] for t in r["trace"] if "output" in t}
    res = r["resolution"]
    refund = res in {"full_refund", "partial_refund"}
    flags = []

    if refund and "get_payment_record" not in outs:
        flags.append("refund without checking payment")
    if res == "replacement" and "check_inventory" not in outs:
        flags.append("replacement without checking stock")

    pay = (outs.get("get_payment_record") or {}).get("data", {})
    if refund and pay.get("status") == "refunded":
        flags.append("refund on an already-refunded order")

    pol = (outs.get("check_return_policy") or {}).get("data", {})
    if refund and pol.get("decision") == "not_eligible":
        flags.append("refund against the policy result")

    failed = [t["tool"] for t in r["trace"]
              if "output" in t and not t["output"].get("ok")]
    if failed and res != "escalate_to_human":
        flags.append(f"decided despite failed tools: {failed}")
    return flags