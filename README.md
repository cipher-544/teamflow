## Orchestration design (Member 1)

Run any mode:

```
python run.py --case C01 --mode hybrid   # single | sequential | parallel | hybrid
```

### Three multi-agent designs

| Mode | Shape | Strength | Weakness |
|---|---|---|---|
| Sequential | Order -> Shipping -> Policy -> Inventory -> Payment -> Reviewer -> Verifier | Simple, each step sees the last | Slowest: total time is the sum |
| Parallel | All 5 specialists start at once -> Reviewer -> Verifier | Fastest start | Each agent fetches the order itself, so repeated tool calls |
| **Hybrid (main)** | Order first -> 4 checks in parallel -> Reviewer -> Verifier | Fast and no repeated calls | Slightly more complex |

### Why hybrid
The order is fetched first because every check needs its ID, item and dates. Shipment, policy, inventory and payment checks do not depend on each other, so they run in parallel. The reviewer needs all the evidence, so it runs after them, and the verifier checks its decision last.

### State and hand-off
All agents share one `CaseState` (see `schemas.py`). Each agent returns only the keys it adds. `outputs`, `tool_calls` and `errors` use `Annotated[list, operator.add]`, so when four agents finish at the same time their results are appended instead of overwriting each other.

### Verifier loop
If the verifier rejects a decision (for example a refund with no evidence), the case goes back to the reviewer once. If it is rejected again, the case is escalated to a human.

### Reliability

| Failure | What the system does |
|---|---|
| Tool error or timeout (10 s) | Retry 2 times, then `status="missing"` |
| Key evidence missing | Reviewer returns `escalate`, listed in `unresolved` |
| Two agents disagree | `status="conflict"`, decision `escalate` |
| Gemini (gemini-3.8-flash) fails or is rate-limited | Switch to Groq (openai/gpt-oss-120b) automatically |
| Both LLMs fail | Return `escalate` with an error, never crash |
| No order ID | Skip the checks, `ask_info` |
| Verifier rejects | Back to the reviewer once, then `escalate` |

Every recommendation has `needs_human=True`: the system only recommends, a human approves.

### When a single agent wins
Simple cases (for example a missing order ID) where coordination costs more than it gives. See the benchmark results for the numbers.