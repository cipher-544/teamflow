# Verifier loop: rejected once -> back to reviewer, rejected again -> stop.
from langgraph.graph import END


def after_verify(state):
    if state.get("verified"):
        return END
    fails = state.get("errors", []).count("verify_failed")
    return "resolution_reviewer" if fails < 2 else END


def add_verify_loop(g):
    g.add_conditional_edges("verifier", after_verify,
                            ["resolution_reviewer", END])