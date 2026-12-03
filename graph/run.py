from agents.real import (order_analyst, shipping_analyst, policy_checker,
                          inventory_checker, payment_checker,
                          resolution_reviewer, verifier)
from graph.sequential import build_sequential
from graph.parallel import build_parallel
from graph.hybrid import build_hybrid
from graph.verify_loop import MAX_TRIES, escalate_to_human
import json, os, time

RECURSION_LIMIT = 15   # hard stop: no graph run can take more than 15 steps
LOG_DIR = "logs"


def _plain(x):
    """Turn Pydantic objects into plain dicts so they can go in a JSON log."""
    return x.model_dump() if hasattr(x, "model_dump") else str(x)


def save_log(case, mode, result, seconds):
    """One line per run in logs/runs.jsonl: input, tool calls, final state."""
    os.makedirs(LOG_DIR, exist_ok=True)
    entry = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "case_id": case.get("case_id"), "mode": mode,
        "input": case,
        "agents": [o.agent for o in result.get("outputs", [])],
        "tool_calls": result.get("tool_calls", []),
        "errors": result.get("errors", []),
        "verifier_feedback": result.get("verifier_feedback", []),
        "recommendation": result.get("recommendation"),
        "verified": result.get("verified"),
        "seconds": round(seconds, 2),
    }
    with open(os.path.join(LOG_DIR, "runs.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, default=_plain) + "\n")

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
    Follows the same rule as the graphs: verify -> retry once -> escalate."""
    state = dict(state)
    for step in [order_analyst, shipping_analyst, policy_checker,
                 inventory_checker, payment_checker]:
        if step is not order_analyst and not state.get("order"):
            break  # no order -> skip the checks
        update = step(state)
        state["outputs"] = state["outputs"] + update.pop("outputs", [])
        state["tool_calls"] = state["tool_calls"] + update.pop("tool_calls", [])
        state["errors"] = state["errors"] + update.pop("errors", [])
        state.update(update)
    state.update(resolution_reviewer(state))
    while True:
        v = verifier(state)
        state["errors"] = state["errors"] + v.pop("errors", [])
        state.update(v)
        if state.get("verified"):
            break
        if state["errors"].count("verify_failed") >= MAX_TRIES:
            state.update(escalate_to_human(state))
            break
        state.update(resolution_reviewer(state))
    return state


def run(case, mode="sequential"):
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")

    state = {**case, "outputs": [], "tool_calls": [], "errors": [],
             "mode": mode}
    start = time.time()

    if mode == "single":
        result = _single_agent(state)
    else:
        if mode not in _GRAPHS:
            builders = {"sequential": build_sequential,
                        "parallel": build_parallel,
                        "hybrid": build_hybrid}
            _GRAPHS[mode] = builders[mode]()
        try:
            result = _GRAPHS[mode].invoke(
                state, config={"recursion_limit": RECURSION_LIMIT})
        except Exception as e:   # GraphRecursionError or any crash -> escalate
            result = {**state, "errors": state["errors"] + [f"graph_error: {e}"]}
            result.update(escalate_to_human(result))
            result["verified"] = False

    save_log(case, mode, result, time.time() - start)
    return result


if __name__ == "__main__":
    for mode in MODES:
        result = run(SAMPLE_CASES["C01"], mode)
        print(f"=== {mode} ===")
        print("decision:", result["recommendation"].decision)
        print("agents:", len(result["outputs"]))
        print("verified:", result["verified"])