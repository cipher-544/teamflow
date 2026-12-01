from agents.specialists import (
    order_analyst, shipping_analyst, policy_checker, resolution_reviewer, verifier,
)
from agents.conflict_rules import apply_conflict_rules


def run_case(case):
    order = order_analyst(case)
    shipping = shipping_analyst(case)
    policy = policy_checker(case)
    rec = resolution_reviewer(case, order, shipping, policy)
    rec = apply_conflict_rules(rec, shipping, complaint=case["complaint"])
    ver = verifier(case, order, shipping, policy, rec)
    return rec, ver