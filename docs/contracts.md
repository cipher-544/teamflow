\# TeamFlow Contracts (DRAFT, pending team approval)



\## Tool response format

Success: { "ok": true, "data": { ... } }

Failure: { "ok": false, "error": { "type": "timeout", "message": "..." } }



\## Tools

\- get\_order(order\_id)

\- get\_shipment\_status(order\_id)

\- check\_return\_policy(item\_category, days\_since\_delivery, reason)

\- check\_inventory(sku)

\- get\_payment\_record(order\_id)



\## Allowed final resolutions

\- full\_refund

\- partial\_refund

\- replacement

\- reship

\- reject\_request

\- escalate\_to\_human



## How agents communicate (shared memory, not A2A)
TeamFlow uses a blackboard design. Every agent reads and writes one shared `CaseState` object in LangGraph instead of sending messages to each other. Parallel agents append to `outputs`, `tool_calls` and `errors`, which use `operator.add`, so nothing is overwritten. The verifier writes `verifier_feedback` into the state, and the reviewer reads it on its retry. Each run's input, tool calls and final state are saved to `logs/runs.jsonl`. We chose shared state over formal A2A because all agents run in one process, so a shared object is simpler, faster and fully traceable.
