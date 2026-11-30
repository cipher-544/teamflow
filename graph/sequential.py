from langgraph.graph import StateGraph, START, END
from schemas import CaseState
from agents.stubs import (order_analyst, shipping_analyst, policy_checker,
                          inventory_checker, payment_checker,
                          resolution_reviewer, verifier)


def build_sequential():
    g = StateGraph(CaseState)

    # 1) Add every agent as a node (names must differ from state keys)
    g.add_node("order_analyst", order_analyst)
    g.add_node("shipping_analyst", shipping_analyst)
    g.add_node("policy_checker", policy_checker)
    g.add_node("inventory_checker", inventory_checker)
    g.add_node("payment_checker", payment_checker)
    g.add_node("resolution_reviewer", resolution_reviewer)
    g.add_node("verifier", verifier)

    # 2) Connect them in a line
    g.add_edge(START, "order_analyst")
    # No order found? Skip checks, go straight to the reviewer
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
    g.add_edge("verifier", END)

    return g.compile()


if __name__ == "__main__":
    app = build_sequential()
    result = app.invoke({
        "case_id": "C01",
        "complaint": "My headphones arrived broken",
        "order_id": "ORD1",
        "outputs": [], "tool_calls": [], "errors": [],
        "mode": "sequential",
    })
    print(result["recommendation"])
    for o in result["outputs"]:
        print("-", o.agent, ":", o.finding)
    print("verified:", result["verified"])