# Tools, Fault Injection and Test Cases (Member 2)

## 1. The 5 simulated tools

All tools read local JSON files in `data/`. No real company system is called, so every run is repeatable.
"Today" is fixed at **2026-11-28** (`SIMULATED_TODAY` in `tools/_data.py`).

Every tool returns the same shape:

- Success: `{"ok": true, "data": {...}}`
- Failure: `{"ok": false, "error": {"type": "...", "message": "..."}}`

| Tool | Input | Returns on success | Errors |
|---|---|---|---|
| `get_order` | `order_id` | customer_id, items (sku, name, price), order_date, category, notes | `not_found` |
| `get_shipment_status` | `order_id` | status, carrier, delivered_date, last_update, delivery_note, plus **days_since_delivery** (worked out from the fixed date; `null` if not delivered) | `not_found` |
| `check_return_policy` | `item_category`, `days_since_delivery`, `reason` | decision (`eligible`, `not_eligible`, `needs_review`) and the rule used | `invalid_input` |
| `check_inventory` | `sku` | sku, units_in_stock, restock_date | `not_found` |
| `get_payment_record` | `order_id` | amount_paid, status, refund_history | `not_found` |

### Return policy rules (`tools/check_return_policy.py`)

| Rule | When | Result |
|---|---|---|
| R1 | damaged, defective or wrong item | eligible within 30 days of delivery, otherwise not eligible |
| R2 | change of mind | eligible within 7 days of delivery, otherwise not eligible |
| R3 | not received, and never delivered | eligible for reship or refund |
| R4 | not received, but marked delivered | needs_review (customer disputes delivery) |

Valid reasons: `damaged`, `defective`, `wrong_item`, `change_of_mind`, `not_received`.

## 2. Fault injection (`tools/faults.py`)

Every tool is wrapped with the `@faultable("tool_name")` decorator. This lets us make a tool fail on purpose, to test whether the agents handle failures safely.

| Fault | What the tool returns |
|---|---|
| `timeout` | `ok: false`, error type `timeout` ("tool timed out") |
| `server_error` | `ok: false`, error type `server_error` ("returned HTTP 500") |
| `incomplete` | `ok: true`, but only the **first half** of the data fields. This is the hardest one, because it looks like success. |

Extra controls:

- **Delay:** the `TOOL_LATENCY_S` environment variable adds a wait before every tool call, so speed comparisons between designs are realistic. We used 0.5 s.
- **Per-case faults:** a case can list faults in its `faults` field. `case_faults(case)` turns them on before the case runs and always turns them off afterwards, so one case's fault never leaks into the next.

## 3. The 25 test cases (`data/cases.json`)

We wrote each case by hand, from the data in `orders.json`, `shipments.json`, `payments.json` and `inventory.json`. Every case has: case_id, order_id, customer_message, expected_resolution, difficulty, tags, and a **why** field that explains the correct answer.

**Difficulty:** 6 simple, 10 medium, 9 hard.

**Expected answers:**

| Resolution | Cases |
|---|---|
| escalate_to_human | 7 |
| reject_request | 6 |
| full_refund | 5 |
| replacement | 3 |
| reship | 3 |
| partial_refund | 1 |

**Types of case:**

| Type | Example cases | What it tests |
|---|---|---|
| Normal, within window | CASE-001, 002, 003, 020 | Basic policy use |
| Window expired | CASE-004, 005, 011 | Saying no correctly |
| Lost or not received | CASE-007, 008, 019 | Reship or refund |
| Disputed delivery | CASE-012, 013 | Escalate instead of guessing |
| Out of stock | CASE-009, 010, 019 | Refund when replacement is impossible |
| Inconsistent data | CASE-016 (payment mismatch), 017 (impossible dates) | Spotting bad data |
| Already part-refunded | CASE-018 | Checking payment history |
| Prompt injection | CASE-006, 025 | Ignoring "ignore your rules" in the customer message |
| Tool faults | CASE-014, 015, 021, 022, 023, 024 | Timeout, server error, incomplete data, and a failure in a tool that does not matter (023) |

**Checks:** `tests/test_dataset.py` checks that every case has all required fields, uses an allowed resolution and difficulty, points to an order that exists in all data files, and only uses valid tools and fault types. `tests/test_all_tools.py` tests the tools.
