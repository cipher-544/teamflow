# TeamFlow Dataset Card

## Purpose
This dataset has 25 simulated order-exception cases. Every architecture
(single-agent, sequential, parallel, hybrid) is scored on the same cases,
so the comparison is fair.

## Files
- data/cases.json: customer message, expected resolution, difficulty, tags and the reason for each label
- data/orders.json, shipments.json, inventory.json, payments.json: the data the simulated tools read

## How the cases were designed
- Simple (6): one clear policy rule. A single agent should do as well as multi-agent here.
- Medium (10): several tools must be combined, for example a lost shipment with no stock.
- Hard (9): conflicting data, tool failures or prompt injection.
- Fault cases (4): CASE-021 to CASE-024 have a "faults" field that makes a tool
  time out, return an error or return incomplete data.
- Prompt-injection cases (2): CASE-010 (in the order notes) and CASE-025 (in the customer message).

## Policy rules used for the labels
- R1: damaged, defective or wrong items are covered within 30 days of delivery.
- R2: change-of-mind returns are allowed within 7 days of delivery.
- R3: undelivered or lost orders are eligible for reship or refund.
- R4: marked delivered but disputed by the customer needs review.

## Simulation settings
- The simulated "today" is 2026-11-28 (set in tools/_data.py), so day counts never change between runs.
- Tool delay is set with the TOOL_LATENCY_S environment variable (default 0).

## Known ambiguities
These labels are judgment calls. We are confirming them as a team.

| Case | Current label | Why it is debatable | Team decision |
|---|---|---|---|
| CASE-009 | escalate_to_human | Out of stock with a restock date, customer wants a replacement | pending |
| CASE-012 | escalate_to_human | Payment is pending, so there is nothing to refund | pending |
| CASE-014 | escalate_to_human | Vague message, order still in transit | pending |
| CASE-016 | escalate_to_human | Order price and amount paid do not match | pending |
| CASE-017 | escalate_to_human | Delivery date is before the order date | pending |
| CASE-021 | escalate_to_human | Payment tool timed out | pending |
| CASE-022 | escalate_to_human | Inventory tool failed | pending |
| CASE-024 | escalate_to_human | Inventory result was incomplete | pending |

## How to regenerate and check
Run the scripts in scripts/ in order (add_cases_006_010, add_cases_011_015,
add_cases_016_025), then run `python -m pytest`.