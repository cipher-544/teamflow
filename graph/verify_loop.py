# Verifier loop: rejected once -> reviewer tries again with the feedback,
# rejected twice -> hand the case to a human.
from langgraph.graph import END
from schemas import Recommendation

MAX_TRIES = 2  # first decision + one retry


def escalate_to_human(state):
    return {"recommendation": Recommendation(
        decision="escalate",
        reason="Verifier rejected the decision twice",
        unresolved=["verifier_rejected"] + state.get("verifier_feedback", []))}


def after_verify(state):
    if state.get("verified"):
        return END
    fails = state.get("errors", []).count("verify_failed")
    return "resolution_reviewer" if fails < MAX_TRIES else "escalate_to_human"


def add_verify_loop(g):
    g.add_node("escalate_to_human", escalate_to_human)
    g.add_conditional_edges("verifier", after_verify,
                            ["resolution_reviewer", "escalate_to_human", END])
    g.add_edge("escalate_to_human", END)