from langgraph.graph import StateGraph, START, END
from schemas import CaseState
from agents.stubs import (order_analyst, shipping_analyst, policy_checker,
                          inventory_checker, payment_checker,
                          resolution_reviewer, verifier)

WAVE1 = ["shipping_analyst", "policy_checker"]     # can we return it?
WAVE2 = ["inventory_checker", "payment_checker"]   # how do we fix it?


def build_hybrid():
    g = StateGraph(CaseState)

    g.add_node("order_analyst", order_analyst)
    g.add_node("shipping_analyst", shipping_analyst)
    g.add_node("policy_checker", policy_checker)
    g.add_node("inventory_checker", inventory_checker)
    g.add_node("payment_checker", payment_checker)
    g.add_node("resolution_reviewer", resolution_reviewer)
    g.add_node("verifier", verifier)

    g.add_edge(START, "order_analyst")
    # Order found? Start wave 1. Else go to the reviewer.
    g.add_conditional_edges(
        "order_analyst",
        lambda s: WAVE1 if s.get("order") else "resolution_reviewer",
        WAVE1 + ["resolution_reviewer"],
    )
    # Wave 2 starts only after BOTH wave 1 agents finish
    g.add_edge(WAVE1, "inventory_checker")
    g.add_edge(WAVE1, "payment_checker")
    # Reviewer waits for BOTH wave 2 agents
    g.add_edge(WAVE2, "resolution_reviewer")
    g.add_edge("resolution_reviewer", "verifier")
    g.add_edge("verifier", END)

    return g.compile()


if __name__ == "__main__":
    app = build_hybrid()
    result = app.invoke({
        "case_id": "C01",
        "complaint": "My headphones arrived broken",
        "order_id": "ORD1",
        "outputs": [], "tool_calls": [], "errors": [],
        "mode": "hybrid",
    })
    print(result["recommendation"])
    for o in result["outputs"]:
        print("-", o.agent, ":", o.finding)
    print("verified:", result["verified"])