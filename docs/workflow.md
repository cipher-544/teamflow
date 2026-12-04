# TeamFlow: Workflow and Agent Dependencies

GitHub draws these diagrams automatically.

## 1. Hybrid (our main design)
The order analyst runs first, because every other check needs the order. The four checkers do not depend on each other, so they run in parallel. The reviewer waits for all of them. The verifier can send the decision back once.

```mermaid
flowchart TD
    C([Customer complaint]) --> O[Order analyst<br/>get_order]
    O -->|order found| S[Shipping analyst<br/>get_shipment_status]
    O -->|order found| P[Policy checker<br/>check_return_policy]
    O -->|order found| I[Inventory checker<br/>check_inventory]
    O -->|order found| Pay[Payment checker<br/>get_payment_record]
    O -->|order missing| R
    S --> R[Resolution reviewer<br/>picks a decision]
    P --> R
    I --> R
    Pay --> R
    R --> V{Verifier<br/>checks decision vs evidence}
    V -->|approved| H([Recommendation<br/>waits for human approval])
    V -->|rejected, try 1| R
    V -->|rejected twice| E([Escalate to human])
```

## 2. Sequential
```mermaid
flowchart LR
    C([Complaint]) --> O[Order] -->|found| S[Shipping] --> P[Policy] --> I[Inventory] --> Pay[Payment] --> R[Reviewer] --> V{Verifier}
    O -->|missing| R
    V -->|ok| H([Human approval])
    V -->|rejected once| R
    V -->|rejected twice| E([Escalate])
```

## 3. Parallel
All five specialists start at once (no order-first step).
```mermaid
flowchart LR
    C([Complaint]) --> O[Order] & S[Shipping] & P[Policy] & I[Inventory] & Pay[Payment]
    O & S & P & I & Pay --> R[Reviewer] --> V{Verifier}
    V -->|ok| H([Human approval])
    V -->|rejected once| R
    V -->|rejected twice| E([Escalate])
```

## 4. Single agent
```mermaid
flowchart LR
    C([Complaint]) --> A[One agent<br/>calls all 5 tools itself] --> H([Recommendation])
```

## 5. Shared state (how agents hand off)
Agents never message each other. Each one reads and writes one shared `CaseState` (see `docs/contracts.md`).
```mermaid
flowchart LR
    subgraph CaseState [Shared CaseState]
      out[outputs: list, append]
      tc[tool_calls: list, append]
      err[errors: list, append]
      rec[recommendation]
      fb[verifier_feedback]
    end
    Specialists -->|append finding + evidence| out
    Specialists -->|append| tc
    Reviewer -->|reads outputs, writes| rec
    Verifier -->|reads rec, writes| fb
    fb -->|read on retry| Reviewer
```

## Guards on every run
- Verifier loop: at most 2 tries (`MAX_TRIES = 2`), then escalate.
- LangGraph `recursion_limit = 15`: hard stop, escalates instead of crashing.
- Any tool or AI failure becomes an escalation, never a guessed refund.
