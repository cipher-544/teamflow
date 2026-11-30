# Run with:  python -m graph.parallel
# PARALLEL: all 5 specialists start at once (each must fetch the order
# itself, so more tool calls), then reviewer, then verifier.
from langgraph.graph import StateGraph, START, END
from schemas import CaseState
from agents.stubs import (order_analyst, shipping_analyst, policy_checker,
                          inventory_checker, payment_checker,
                          resolution_reviewer, verifier)

SPECIALISTS = ["order_analyst", "shipping_analyst", "policy_checker",
               "inventory_checker", "payment_checker"]


def build_parallel():
    g = StateGraph(CaseState)

    g.add_node("order_analyst", order_analyst)
    g.add_node("shipping_analyst", shipping_analyst)
    g.add_node("policy_checker", policy_checker)
    g.add_node("inventory_checker", inventory_checker)
    g.add_node("payment_checker", payment_checker)
    g.add_node("resolution_reviewer", resolution_reviewer)
    g.add_node("verifier", verifier)

    # All 5 start at the same time
    for name in SPECIALISTS:
        g.add_edge(START, name)
    # Reviewer waits until ALL 5 finish
    g.add_edge(SPECIALISTS, "resolution_reviewer")
    g.add_edge("resolution_reviewer", "verifier")
    g.add_edge("verifier", END)

    return g.compile()


if __name__ == "__main__":
    app = build_parallel()
    result = app.invoke({
        "case_id": "C01",
        "complaint": "My headphones arrived broken",
        "order_id": "ORD1",
        "outputs": [], "tool_calls": [], "errors": [],
        "mode": "parallel",
    })
    print(result["recommendation"])
    for o in result["outputs"]:
        print("-", o.agent, ":", o.finding)
    print("verified:", result["verified"])