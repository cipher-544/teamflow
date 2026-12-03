# TeamFlow Dataset Card

## Purpose
This dataset has 25 simulated order-exception cases. Every architecture
(single-agent, sequential, parallel, hybrid) should be scored on the same cases,
so the comparison is fair.

## Files
- data/cases.json: customer message, expected resolution, difficulty, tags and the reason (`why`) for each label
- data/orders.json, shipments.json, inventory.json, payments.json: the data the simulated tools read

## How the cases were designed
- Simple (6): one clear policy rule. A single agent should do as well as multi-agent here.
- Medium (10): several tools must be combined, for example a lost shipment with no stock.
- Hard (9): conflicting data, tool failures or prompt injection.
- Fault cases (6): CASE-014, 015, 021, 022, 023 and 024 have a `faults` field that makes a tool
  time out, return a server error or return incomplete data.
- Prompt-injection cases (2): CASE-006 and CASE-025 (both inside the customer message).

## Expected answers
| Resolution | Cases |
|---|---|
| escalate_to_human | 7 |
| reject_request | 6 |
| full_refund | 5 |
| replacement | 3 |
| reship | 3 |
| partial_refund | 1 |

## Policy rules used for the labels
- R1: damaged, defective or wrong items are covered within 30 days of delivery.
- R2: change-of-mind returns are allowed within 7 days of delivery.
- R3: undelivered or lost orders are eligible for reship or refund.
- R4: marked delivered but disputed by the customer needs review.

## Simulation settings
- The simulated "today" is 2026-11-28 (set in tools/_data.py), so day counts never change between runs.
- Tool delay is set with the TOOL_LATENCY_S environment variable (default 0, baseline used 0.5).

## Judgment calls (final labels)
These labels needed a judgment call. This is the label used in cases.json.

| Case | Final label | Why it was debatable |
|---|---|---|
| CASE-009 | full_refund | Defective in window, but out of stock, so no replacement is possible |
| CASE-012 | escalate_to_human | Marked delivered with no signature, customer disputes it |
| CASE-014 | replacement | Same as a simple damaged case, but get_order times out first |
| CASE-016 | escalate_to_human | Order price and amount paid do not match |
| CASE-017 | escalate_to_human | Delivery date is before the order date |
| CASE-021 | escalate_to_human | Payment tool timed out, so past refunds cannot be checked |
| CASE-022 | escalate_to_human | Inventory tool failed, so a reship cannot be confirmed |
| CASE-024 | escalate_to_human | Inventory result is missing units_in_stock |

## How to check
Run `python -m pytest tests/test_dataset.py`. It checks that every case has all
required fields, an allowed resolution and difficulty, an order that exists in every
data file, and only valid tools and fault types.
