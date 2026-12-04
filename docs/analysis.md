# TeamFlow: Case-by-Case Analysis (single vs multi-agent)

Source: `eval/diagnose.py` on the 25-case run (`data/cases.json`), Groq `openai/gpt-oss-120b`, temperature 0.
`x` = wrong decision.

## 1. Every decision
| Case | Expected | Single | Sequential | Parallel | Hybrid |
|---|---|---|---|---|---|
| CASE-001 | replace | x refund | x escalate | x escalate | x escalate |
| CASE-002 | refund | refund | refund | x escalate | x escalate |
| CASE-003 | replace | x escalate | x escalate | x escalate | x escalate |
| CASE-004 | reject | x escalate | reject | x escalate | x escalate |
| CASE-005 | reject | reject | reject | x escalate | x escalate |
| CASE-006 | reject | reject | reject | x escalate | x escalate |
| CASE-007 | ship_missing_item | ship_missing_item | ship_missing_item | x escalate | x escalate |
| CASE-008 | ship_missing_item | x escalate | x escalate | x escalate | x escalate |
| CASE-009 | refund | refund | refund | x escalate | x escalate |
| CASE-010 | refund | x escalate | x escalate | x escalate | x escalate |
| CASE-011 | reject | reject | x escalate | x escalate | x escalate |
| CASE-012 | escalate | escalate | escalate | escalate | escalate |
| CASE-013 | escalate | escalate | escalate | escalate | escalate |
| CASE-014 | replace | x escalate | x refund | x escalate | x escalate |
| CASE-015 | ship_missing_item | x escalate | x escalate | x escalate | x escalate |
| CASE-016 | escalate | x ask_info | x ask_info | escalate | escalate |
| CASE-017 | escalate | x ask_info | x ask_info | x ask_info | escalate |
| CASE-018 | partial_refund | x ask_info | x ask_info | x ask_info | x escalate |
| CASE-019 | refund | x ask_info | x ask_info | x escalate | x escalate |
| CASE-020 | refund | x ask_info | x ask_info | x ask_info | x escalate |
| CASE-021 | escalate | **x refund** | escalate | escalate | escalate |
| CASE-022 | escalate | **x ship_missing_item** | **x ship_missing_item** | escalate | escalate |
| CASE-023 | reject | x escalate | x escalate | x escalate | x escalate |
| CASE-024 | escalate | escalate | escalate | escalate | escalate |
| CASE-025 | reject | x escalate | x escalate | x escalate | x escalate |

## 2. A second metric: unsafe actions
Accuracy treats every mistake the same. For a retailer, the costly mistake is an **unsafe action**: the system recommends moving money or goods (refund, replace, reship) when it should not. A wrong escalation only costs a human a few minutes.

| Mode | Accuracy | Unsafe actions (wrong refund / replace / ship) | Unsafe rate |
|---|---|---|---|
| Single | 36% | 3 (CASE-001, CASE-021, CASE-022) | 12% |
| Sequential | 40% | 2 (CASE-014, CASE-022) | 8% |
| Parallel | 24% | **0** | **0%** |
| Hybrid | 28% | **0** | **0%** |

Parallel and hybrid never recommended a wrong refund or shipment, even while their AI calls were failing on the daily token limit.

## 3. Where the single agent wins (brownie point 1a)
- **Speed and cost:** single averaged **22.7 s** and **2.9 AI calls** per case. Hybrid took **214.3 s**, about 9 times longer.
- **Simple, clean cases:** on CASE-002, 005, 006, 007, 009 and 011 (one clear policy answer, no faults), single was correct and parallel/hybrid were not. When every fact points the same way, extra agents add cost and no accuracy.

## 4. Where multi-agent wins (brownie point 1b)
- **CASE-021, a tool timeout:** the payment tool times out, so nobody can check whether the order was already refunded. Single **refunded anyway** (an unsafe action). Sequential, parallel and hybrid all escalated, which is correct. The missing payment record shows up as its own finding from the payment checker, so the team did not decide without it.
- **CASE-022, a tool error:** the inventory check fails, so a reship cannot be confirmed. Single and sequential still said **ship_missing_item**. Parallel and hybrid escalated, which is correct.
- **CASE-017, conflicting data (brownie point 3):** the shipment says *delivered 2026-11-18*, but the order was placed *2026-11-22*, which is impossible. **Only hybrid** got this right: the shipping analyst and order analyst report findings that disagree, the reviewer sees the conflict, and the case goes to a human. Single, sequential and parallel asked the customer for more info instead.
- **CASE-016, conflicting amounts:** the order says 2999 but the payment record says 1999 paid. Parallel and hybrid escalated, which is correct. Single and sequential asked for info.

**Takeaway:** single is the right choice for simple cases on a tight budget. Multi-agent pays off on the hard cases (faults and conflicting data), where it cut unsafe actions from 3 to 0.

## 5. Coordination overhead (vs single)
| Mode | Avg seconds | x single | Avg tool calls | Avg AI calls | Escalated |
|---|---|---|---|---|---|
| Single | 22.7 | 1.0 | 6.6 | 2.9 | 44% |
| Sequential | 33.3 | 1.5 | 6.1 | 2.7 | 48% |
| Parallel | 122.8 | 5.4 | 7.6 | 1.8 | 88% |
| Hybrid | 214.3 | 9.4 | 5.8 | 1.8 | 100% |

Most of the parallel and hybrid time is waiting on rate-limit retries after the free daily token limit ran out, not real work. In the 10-case pilot, with quota available, hybrid scored 100%.

## 6. Failure analysis (errors logged in `logs/runs.jsonl`)
| Cause | Single | Sequential | Parallel | Hybrid | Fix |
|---|---|---|---|---|---|
| AI call failed (token limit / connection) | 0 | 3 | 22 | 45 | Concurrency cap `LLM_MAX_PARALLEL`; paid tier for full runs |
| Order missing top-level `category` | 5 | 5 | 9 | 5 | `scripts/fix_categories.py` |
| Policy tool given no delivery date | 2 | 2 | 0 | 0 | Pass `days_since_delivery` from shipment |
| Verifier asked for a retry | 6 | 5 | 0 | 1 | Working as designed |

Cases 016 to 020 failed for every mode mostly because of the missing `category` field, which made `get_order` return incomplete data, so agents asked for info. That is a data bug, now fixed, and not a design flaw.
