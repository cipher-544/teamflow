# Run with:  python -m graph.sequential
from langgraph.graph import StateGraph, START, END
from schemas import CaseState
from agents.stubs import (order_analyst, shipping_analyst, policy_checker,
                          inventory_checker, payment_checker,
                          resolution_reviewer, verifier)
from graph.verify_loop import add_verify_loop


def build_sequential():
    g = StateGraph(CaseState)

    g.add_node("order_analyst", order_analyst)
    g.add_node("shipping_analyst", shipping_analyst)
    g.add_node("policy_checker", policy_checker)
    g.add_node("inventory_checker", inventory_checker)
    g.add_node("payment_checker", payment_checker)
    g.add_node("resolution_reviewer", resolution_reviewer)
    g.add_node("verifier", verifier)

    g.add_edge(START, "order_analyst")
    g.add_conditional_edges(
        "order_analyst",
        lambda s: "shipping_analyst" if s.get("order") else "resolution_reviewer",
        ["shipping_analyst", "resolution_reviewer"],
    )
    g.add_edge("shipping_analyst", "policy_checker")
    g.add_edge("policy_checker", "inventory_checker")
    g.add_edge("inventory_checker", "payment_checker")
    g.add_edge("payment_checker", "resolution_reviewer")
    g.add_edge("resolution_reviewer", "verifier")
    add_verify_loop(g)

    return g.compile()


if __name__ == "__main__":
    app = build_sequential()
    result = app.invoke({
        "case_id": "C01", "complaint": "My headphones arrived broken",
        "order_id": "ORD1", "outputs": [], "tool_calls": [], "errors": [],
        "mode": "sequential",
    })
    print(result["recommendation"])
    print("verified:", result["verified"])