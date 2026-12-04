# agents/real.py
# Real agents in the state -> dict shape the graphs need.
# Data comes from Member 2's tools. LLM thinking comes from Member 3's agents.
# Test with:  python -m agents.real
from schemas import AgentOutput, Recommendation
from reliability import call_tool
from tools.get_order import get_order
from tools.get_shipment_status import get_shipment_status
from tools.check_return_policy import check_return_policy
from tools.check_inventory import check_inventory
from tools.get_payment_record import get_payment_record
from agents import specialists as m3   # Member 3's LLM agents
from agents.conflict_rules import apply_conflict_rules   # Member 3's rules
from agents.schemas import (OrderFindings, ShippingFindings, PolicyFindings,
                            ResolutionRecommendation)

# Member 3's words -> our Decision list in schemas.py
DECISION_MAP = {"refund": "refund", "replacement": "replace",
                "escalate": "escalate", "reject": "reject"}


# ---------- small helpers ----------

def _reason(complaint):
    """Turn the customer's words into a reason Member 2's policy tool knows."""
    c = (complaint or "").lower()
    if any(w in c for w in ["never arrived", "not received", "didn't receive",
                            "did not receive", "never received", "missing"]):
        return "not_received"
    if any(w in c for w in ["wrong item", "wrong product", "different item"]):
        return "wrong_item"
    if any(w in c for w in ["broken", "damaged", "cracked", "smashed"]):
        return "damaged"
    if any(w in c for w in ["not working", "defective", "stopped working", "faulty"]):
        return "defective"
    return "change_of_mind"


# Fields each tool must return. If one is missing, the data is not trusted.
REQUIRED = {
    "get_order": ["customer_id", "items", "order_date", "category"],
    "get_shipment_status": ["status", "carrier", "delivered_date", "days_since_delivery"],
    "get_payment_record": ["amount_paid", "status", "refund_history"],
    "check_inventory": ["sku", "units_in_stock", "restock_date"],
    "check_return_policy": ["decision", "rule"],
}


def _fetch(state, fn, **args):
    """Call a tool safely. Returns (data or None, ToolCall, error text or None).
    Data with missing fields counts as a failure, so the case escalates."""
    tc = call_tool(fn, **args)
    if not tc.ok:
        return None, tc, f"{tc.tool}: {tc.error}"
    data = tc.output if isinstance(tc.output, dict) else {}
    gone = [k for k in REQUIRED.get(tc.tool, []) if k not in data]
    if gone:
        tc.ok = False
        tc.error = "incomplete: missing " + ", ".join(gone)
        return None, tc, f"{tc.tool}: {tc.error}"
    return tc.output, tc, None


def _missing(name, why, tool_calls=None, errors=None):
    out = {"outputs": [AgentOutput(agent=name, finding=why, status="missing",
                                   confidence=0.0)]}
    if tool_calls:
        out["tool_calls"] = tool_calls
    if errors:
        out["errors"] = errors
    return out


def _find(state, agent):
    """Get one agent's output back from the shared state."""
    for o in state.get("outputs", []):
        if o.agent == agent:
            return o
    return None


def _shipment(state):
    """Shipment for this order (used by more than one agent)."""
    data, tc, e = _fetch(state, get_shipment_status, order_id=state["order_id"])
    return data, tc, e


# ---------- the 7 agents ----------

def order_analyst(state):
    if not state.get("order_id"):
        return _missing("order_analyst", "No order ID given")
    order, tc, e = _fetch(state, get_order, order_id=state["order_id"])
    if order is None:
        return _missing("order_analyst", "Order not found", [tc], [e])
    order = {"order_id": state["order_id"], **order}
    case = {"complaint": state.get("complaint", ""), "order": order}
    f = m3.order_analyst(case)                       # LLM call
    return {"order": order, "tool_calls": [tc],
            "outputs": [AgentOutput(agent="order_analyst",
                        finding=f"Order {order['order_id']} found, total {f.total_amount}",
                        evidence=[f.model_dump()], confidence=f.confidence,
                        status="ok" if not f.issues else "conflict")]}


def shipping_analyst(state):
    if not state.get("order_id"):
        return _missing("shipping_analyst", "No order ID, cannot check shipping")
    ship, tc, e = _shipment(state)
    if ship is None:
        return _missing("shipping_analyst", "Shipment not found", [tc], [e])
    case = {"complaint": state.get("complaint", ""), "shipment": ship}
    f = m3.shipping_analyst(case)                    # LLM call
    return {"tool_calls": [tc],
            "outputs": [AgentOutput(agent="shipping_analyst",
                        finding=f"Status {f.delivery_status}, matches claim: {f.matches_customer_claim}",
                        evidence=[f.model_dump(), ship], confidence=f.confidence,
                        status="ok" if f.matches_customer_claim else "conflict")]}


def policy_checker(state):
    # Uses Member 2's policy tool (the one source of truth), no LLM.
    if not state.get("order_id"):
        return _missing("policy_checker", "No order ID, cannot check policy")
    order, tc1, e1 = _fetch(state, get_order, order_id=state["order_id"])
    ship, tc2, e2 = _shipment(state)
    calls = [tc1, tc2]
    if order is None or ship is None:
        return _missing("policy_checker", "Order or shipment missing",
                        calls, [x for x in (e1, e2) if x])
    reason = _reason(state.get("complaint"))
    rule, tc3, e3 = _fetch(state, check_return_policy,
                           item_category=order.get("category", ""),
                           days_since_delivery=ship.get("days_since_delivery"),
                           reason=reason)
    calls.append(tc3)
    if rule is None:
        return _missing("policy_checker", "Policy tool failed", calls, [e3])
    return {"tool_calls": calls,
            "outputs": [AgentOutput(agent="policy_checker",
                        finding=f"{rule.get('decision')} ({reason}): {rule.get('rule', 'no rule given')}",
                        evidence=[rule], confidence=0.95)]}


def inventory_checker(state):
    if not state.get("order_id"):
        return _missing("inventory_checker", "No order ID, cannot check stock")
    order, tc1, e1 = _fetch(state, get_order, order_id=state["order_id"])
    if order is None:
        return _missing("inventory_checker", "Order not found", [tc1], [e1])
    sku = order["items"][0]["sku"]
    stock, tc2, e2 = _fetch(state, check_inventory, sku=sku)
    if stock is None:
        return _missing("inventory_checker", "Stock check failed", [tc1, tc2], [e2])
    return {"tool_calls": [tc1, tc2],
            "outputs": [AgentOutput(agent="inventory_checker",
                        finding=f"{sku}: {stock}", evidence=[stock], confidence=0.95)]}


def payment_checker(state):
    if not state.get("order_id"):
        return _missing("payment_checker", "No order ID, cannot check payment")
    pay, tc, e = _fetch(state, get_payment_record, order_id=state["order_id"])
    if pay is None:
        return _missing("payment_checker", "Payment record not found", [tc], [e])
    return {"tool_calls": [tc],
            "outputs": [AgentOutput(agent="payment_checker",
                        finding=f"Payment: {pay}", evidence=[pay], confidence=0.95)]}


def lost_order_rule(state):
    """Plain rule for a lost parcel (idea from Member 3).
    Only when the carrier itself says 'lost' AND policy says eligible.
    'Delivered but customer says missing' (like B05) is NOT handled here,
    it still goes to the LLM, which should escalate.
    Returns a Recommendation, or None if the rule does not apply."""
    if _reason(state.get("complaint")) != "not_received":
        return None
    s, p, inv = (_find(state, "shipping_analyst"), _find(state, "policy_checker"),
                 _find(state, "inventory_checker"))
    ship = s.evidence[1] if s and len(s.evidence) > 1 else {}
    if ship.get("status") != "lost":
        return None
    if not (p and p.evidence and p.evidence[0].get("decision") == "eligible"):
        return None
    stock = inv.evidence[0].get("units_in_stock", 0) if inv and inv.evidence else 0
    refs = [x.agent for x in state.get("outputs", []) if x.status != "missing"]
    if stock > 0:
        return Recommendation(decision="ship_missing_item",
                              reason="Carrier says the parcel is lost and the item is in stock, so send it again",
                              evidence_refs=refs)
    return Recommendation(decision="refund",
                          reason="Carrier says the parcel is lost and the item is out of stock, so refund",
                          evidence_refs=refs)


def resolution_reviewer(state):
    if not state.get("order"):
        return {"recommendation": Recommendation(
            decision="ask_info", reason="Order ID missing or order not found",
            unresolved=["order_id"])}

    # Clear-cut lost parcel: decide by rule, no LLM call needed
    rule = lost_order_rule(state)
    if rule is not None:
        return {"recommendation": rule}

    o, s, p = (_find(state, "order_analyst"), _find(state, "shipping_analyst"),
               _find(state, "policy_checker"))
    order_f = OrderFindings(**o.evidence[0]) if o and o.evidence else None
    ship_f = ShippingFindings(**s.evidence[0]) if s and s.evidence else None
    # Policy from Member 2's tool, written in Member 3's format
    policy_f = PolicyFindings(order_id=state["order_id"],
                              refund_allowed=bool(p and p.evidence and
                                                  p.evidence[0].get("decision") == "eligible"),
                              rule_applied=p.finding if p else "unknown",
                              confidence=p.confidence if p else 0.0)
    case = {"complaint": state.get("complaint", "")}
    # Inventory + payment go in as extra facts for the reviewer
    extra = [x.finding for x in (_find(state, "inventory_checker"),
                                 _find(state, "payment_checker")) if x]
    if extra:
        case["complaint"] += "\n(Extra facts: " + "; ".join(extra) + ")"
    # 2nd try: tell the reviewer why the verifier said no
    if "verify_failed" in state.get("errors", []):
        fb = state.get("verifier_feedback") or ["no reason given"]
        case["complaint"] += ("\n(Your previous decision was rejected by the verifier. "
                              "Fix these problems, or choose escalate if you cannot: "
                              + "; ".join(fb) + ")")

    rec = m3.resolution_reviewer(case, order_f, ship_f, policy_f)   # LLM call
    rec = apply_conflict_rules(rec, ship_f, tool_errors=state.get("errors"),
                               complaint=state.get("complaint", ""))

    refs = [x.agent for x in state.get("outputs", []) if x.status != "missing"]
    decision = DECISION_MAP.get(rec.resolution, "escalate")
    unresolved = list(rec.unresolved_conditions)
    reason = rec.reasoning
    # Guard: never decide money or shipping on missing evidence
    gaps = [x.agent for x in state.get("outputs", []) if x.status == "missing"]
    if gaps and decision in ("refund", "partial_refund", "replace", "ship_missing_item"):
        decision = "escalate"
        reason = ("Escalated: evidence missing from " + ", ".join(gaps)
                  + ", so it is not safe to decide money or shipping.")
        unresolved += [g + ": evidence missing" for g in gaps]
    # Retry must change: same answer the verifier already rejected -> escalate
    old = state.get("recommendation")
    if ("verify_failed" in state.get("errors", []) and old
            and old.decision == decision and decision != "escalate"):
        decision = "escalate"
        reason = (f"Verifier rejected '{old.decision}' and the retry gave the same "
                  "answer: " + "; ".join(state.get("verifier_feedback") or []))
        unresolved.append("retry_repeated_decision")
    return {"recommendation": Recommendation(
        decision=decision, reason=reason,
        evidence_refs=refs, unresolved=unresolved)}


def verifier(state):
    rec = state.get("recommendation")
    if rec is None:
        return {"verified": False, "errors": ["verify_failed"],
                "verifier_feedback": ["No recommendation was produced"]}
    # Hard rule first: money or replacement needs evidence
    if rec.decision in ("refund", "partial_refund", "replace",
                        "ship_missing_item") and not rec.evidence_refs:
        return {"verified": False, "errors": ["verify_failed"],
                "verifier_feedback": ["Refund or replacement needs evidence_refs"]}
    # Nothing to check with the LLM for ask_info / escalate
    if rec.decision in ("ask_info", "escalate"):
        return {"verified": True}
    # Reship: check it in code. The carrier must really say "lost".
    if rec.decision == "ship_missing_item":
        s = _find(state, "shipping_analyst")
        ship = s.evidence[1] if s and len(s.evidence) > 1 else {}
        if ship.get("status") == "lost":
            return {"verified": True}
        return {"verified": False, "errors": ["verify_failed"],
                "verifier_feedback": ["Reship needs the carrier to say the parcel is lost"]}
    # Member 3's LLM verifier
    case = {"complaint": state.get("complaint", "")}
    findings = {a: (_find(state, a).evidence if _find(state, a) else [])
                for a in ("order_analyst", "shipping_analyst", "policy_checker")}
    m3_rec = ResolutionRecommendation(
        order_id=state.get("order_id") or "",
        resolution={"replace": "replacement"}.get(rec.decision, rec.decision)
        if rec.decision in ("refund", "replace", "escalate", "reject") else "escalate",
        reasoning=rec.reason, supporting_evidence=rec.evidence_refs,
        unresolved_conditions=rec.unresolved, confidence=0.8)
    v = m3.verifier(case, findings["order_analyst"], findings["shipping_analyst"],
                    findings["policy_checker"], m3_rec)       # LLM call
    if v.approved:
        return {"verified": True}
    fb = list(v.problems_found)
    if v.suggested_resolution:
        fb.append(f"Verifier suggests: {v.suggested_resolution}")
    return {"verified": False, "errors": ["verify_failed"],
            "verifier_feedback": fb or ["Verifier rejected without a reason"]}


if __name__ == "__main__":
    s = {"case_id": "T1", "complaint": "My headphones arrived broken",
         "order_id": "ORD-1001", "outputs": [], "tool_calls": [], "errors": []}
    for step in (order_analyst, shipping_analyst, policy_checker,
                 inventory_checker, payment_checker):
        u = step(s)
        s["outputs"] += u.pop("outputs", [])
        s["tool_calls"] += u.pop("tool_calls", [])
        s["errors"] += u.pop("errors", [])
        s.update(u)
        print(step.__name__, "->", s["outputs"][-1].finding)
    s.update(resolution_reviewer(s))
    print("decision:", s["recommendation"].decision)
    v = verifier(s)
    print("verified:", v["verified"])