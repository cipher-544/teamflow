# TeamFlow Contracts: Roles, Tools and Hand-off Schema

Source of truth in code: `schemas.py`, `agents/specialists.py`, `tools/`.

## 1. Agent roles
| Agent | Job | Tool it calls | Writes to state |
|---|---|---|---|
| order_analyst | Find the order and its items | `get_order` | `order`, one `AgentOutput` |
| shipping_analyst | Was it shipped, delivered, lost or delayed? | `get_shipment_status` | one `AgentOutput` |
| policy_checker | Is the item still returnable for this reason? | `check_return_policy` | one `AgentOutput` |
| inventory_checker | Is a replacement in stock? | `check_inventory` | one `AgentOutput` |
| payment_checker | What was paid, already refunded? | `get_payment_record` | one `AgentOutput` |
| resolution_reviewer | Combine all findings into one decision | none (reads state) | `recommendation` |
| verifier | Check the decision matches the evidence | none (reads state) | `verified`, `verifier_feedback`, `errors` |
| single agent (baseline) | Does every step alone | all 5 tools | `recommendation` |

## 2. Tools
Every tool returns the same shape.

Success: `{"ok": true, "data": {...}}`
Failure: `{"ok": false, "error": {"type": "timeout | not_found | bad_input", "message": "..."}}`

| Tool | Input |
|---|---|
| `get_order` | `order_id` |
| `get_shipment_status` | `order_id` |
| `check_return_policy` | `item_category, days_since_delivery, reason` |
| `check_inventory` | `sku` |
| `get_payment_record` | `order_id` |

Each call is logged as a `ToolCall`: `tool, args, ok, output, error, ms`.

## 3. What every agent returns: `AgentOutput`
| Field | Type | Meaning |
|---|---|---|
| `agent` | str | Agent name, e.g. `shipping_analyst` |
| `finding` | str | One-sentence conclusion |
| `evidence` | list of dict | Tool outputs this finding is based on |
| `confidence` | float 0-1 | How sure the agent is |
| `status` | `ok`, `missing`, `conflict` | `conflict` when two sources disagree |

## 4. Final answer: `Recommendation`
| Field | Type | Meaning |
|---|---|---|
| `decision` | `refund`, `partial_refund`, `replace`, `reject`, `escalate`, `ask_info`, `ship_missing_item` | What to do |
| `reason` | str | Why |
| `evidence_refs` | list of str | Which findings support it |
| `unresolved` | list of str | Open questions |
| `needs_human` | bool, always true | A human approves every decision |

## 5. Hand-off: the shared `CaseState`
| Field | How it is written |
|---|---|
| `case_id`, `complaint`, `order_id`, `mode` | Set at the start |
| `order` | Written by order_analyst |
| `outputs` | Appended (`operator.add`), so parallel agents never overwrite each other |
| `tool_calls` | Appended |
| `errors` | Appended (`verify_failed`, crash reasons) |
| `recommendation` | Written by reviewer |
| `verified`, `verifier_feedback` | Written by verifier, read by reviewer on retry |

## 6. How agents communicate (shared memory, not A2A)
TeamFlow uses a blackboard design. Every agent reads and writes one shared `CaseState` object in LangGraph instead of sending messages to each other. Parallel agents append to `outputs`, `tool_calls` and `errors`, so nothing is overwritten. The verifier writes `verifier_feedback` into the state, and the reviewer reads it on its retry. Each run's input, tool calls and final state are saved to `logs/runs.jsonl`. We chose shared state over formal A2A because all agents run in one process, so a shared object is simpler, faster and fully traceable.
