from agents.real import (order_analyst, shipping_analyst, policy_checker,
                          inventory_checker, payment_checker,
                          resolution_reviewer, verifier)
from graph.sequential import build_sequential
from graph.parallel import build_parallel
from graph.hybrid import build_hybrid

MODES = ["single", "sequential", "parallel", "hybrid"]

# Sample cases using Member 2's data (data/orders.json)
SAMPLE_CASES = {
    "C01": {"case_id": "C01", "complaint": "My headphones arrived broken",
            "order_id": "ORD-1001"},
    "C02": {"case_id": "C02", "complaint": "Where is my refund?",
            "order_id": None},
    "C03": {"case_id": "C03", "complaint": "My backpack never arrived",
            "order_id": "ORD-1003"},
}

_GRAPHS = {}  # build each graph only once


def _single_agent(state):
    """Baseline: one 'agent' does every step itself, no graph.
    Member 2 replaces this with the real single-agent baseline."""
    state = dict(state)
    steps = [order_analyst]
    for step in steps + [shipping_analyst, policy_checker,
                         inventory_checker, payment_checker]:
        if step is not order_analyst and not state.get("order"):
            break  # no order -> skip the checks
        update = step(state)
        state["outputs"] = state["outputs"] + update.pop("outputs", [])
        state.update(update)
    state.update(resolution_reviewer(state))
    state.update(verifier(state))
    return state


def run(case, mode="sequential"):
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")

    state = {**case, "outputs": [], "tool_calls": [], "errors": [],
             "mode": mode}

    if mode == "single":
        return _single_agent(state)

    if mode not in _GRAPHS:
        builders = {"sequential": build_sequential,
                    "parallel": build_parallel,
                    "hybrid": build_hybrid}
        _GRAPHS[mode] = builders[mode]()
    return _GRAPHS[mode].invoke(state)


if __name__ == "__main__":
    for mode in MODES:
        result = run(SAMPLE_CASES["C01"], mode)
        print(f"=== {mode} ===")
        print("decision:", result["recommendation"].decision)
        print("agents:", len(result["outputs"]))
        print("verified:", result["verified"])