# Test with:  python -c "import agents.stubs; print('stubs OK')"
# Fake agents so the graphs can run before the real ones are ready.
from schemas import AgentOutput, Recommendation


def order_analyst(state):
    if not state.get("order_id"):
        return {"outputs": [AgentOutput(agent="order_analyst",
                finding="No order ID given", status="missing")]}
    order = {"order_id": state["order_id"], "item": "Headphones",
             "sku": "SKU1", "category": "electronics", "days_since_delivery": 3}
    return {"order": order,
            "outputs": [AgentOutput(agent="order_analyst",
                         finding="Order found", evidence=[order], confidence=0.9)]}


def _check(name, finding):
    def agent(state):
        return {"outputs": [AgentOutput(agent=name, finding=finding, confidence=0.8)]}
    agent.__name__ = name
    return agent


shipping_analyst = _check("shipping_analyst", "Delivered 3 days ago")
policy_checker = _check("policy_checker", "Within 7-day return window")
inventory_checker = _check("inventory_checker", "Replacement in stock")
payment_checker = _check("payment_checker", "Paid once, no duplicate")


def resolution_reviewer(state):
    if not state.get("order"):
        rec = Recommendation(decision="ask_info", reason="Order ID missing",
                             unresolved=["order_id"])
    else:
        rec = Recommendation(decision="replace",
                             reason="Damaged item, in window, in stock",
                             evidence_refs=[o.agent for o in state["outputs"]])
    return {"recommendation": rec}


def verifier(state):
    return {"verified": state.get("recommendation") is not None}