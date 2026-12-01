from graph.run import run

case = {
    "case_id": "T1",
    "complaint": "My headphones arrived broken",
    "order_id": "ORD-1001",
    "outputs": [], "tool_calls": [], "errors": [],
}

r = run(case, "hybrid")
rec = r["recommendation"]
print("Decision:", rec.decision)
print("Reason:", rec.reason)
for o in r["outputs"]:
    print(" -", o.agent, ":", o.finding)
print("Verified:", r["verified"])