import json
from agents.base import run_agent
from agents.prompts import build
from agents.policy import RETURN_POLICY
from agents.schemas import (
    OrderFindings, ShippingFindings, PolicyFindings,
    ResolutionRecommendation, VerificationResult,
)


def j(x):
    return json.dumps(x, indent=2, default=lambda o: o.model_dump() if hasattr(o, "model_dump") else str(o))


def order_analyst(case):
    p = build("Order Analyst. Job: summarise what was ordered, when, and the amount, and flag anything odd.",
              "order", complaint=case["complaint"], order=j(case["order"]))
    return run_agent(p, OrderFindings)


def shipping_analyst(case):
    p = build("Shipping Analyst. Job: compare the shipment data with the customer's complaint.",
              "shipping", complaint=case["complaint"], shipment=j(case["shipment"]))
    return run_agent(p, ShippingFindings)


def policy_checker(case):
    p = build("Policy Checker. Job: decide whether the return policy allows a refund for this case.",
              "policy", policy=RETURN_POLICY, complaint=case["complaint"],
              order=j(case["order"]), shipment=j(case["shipment"]))
    return run_agent(p, PolicyFindings)


def resolution_reviewer(case, order, shipping, policy):
    p = build("Resolution Reviewer. Job: choose refund, replacement, escalate or reject using all findings.",
              "resolution", complaint=case["complaint"], order_findings=j(order),
              shipping_findings=j(shipping), policy_findings=j(policy))
    return run_agent(p, ResolutionRecommendation)


def verifier(case, order, shipping, policy, rec):
    p = build("Verifier. Job: check the recommendation against the policy and the findings. Approve only if it is consistent.",
              "verification", policy=RETURN_POLICY, complaint=case["complaint"],
              order_findings=j(order), shipping_findings=j(shipping),
              policy_findings=j(policy), recommendation=j(rec))
    return run_agent(p, VerificationResult)