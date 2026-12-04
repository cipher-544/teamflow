# TeamFlow: System Design and Results (Devansh, Member 1)

## 1. Problem
An online store gets support cases like "my headphones arrived broken" or "my parcel never came". Resolving one needs facts from five places: the order, the shipment, the return policy, the stock and the payment. We built a team of AI agents that gathers those facts, recommends a resolution, and hands it to a human for approval.

## 2. The agents
| Agent | Job | Tool |
|---|---|---|
| Order analyst | Finds the order, item and dates | `get_order` |
| Shipping analyst | Checks delivery status vs the claim | `get_shipment_status` |
| Policy checker | Is the request inside the return rules? | `check_return_policy` |
| Inventory checker | Is a replacement in stock? | `check_inventory` |
| Payment checker | What was paid, any refund already made? | `get_payment_record` |
| Resolution reviewer | Picks the resolution from all evidence (LLM) | none |
| Verifier | Double-checks the decision (rules + LLM) | none |

## 3. Four designs
| Mode | Shape | Strength | Weakness |
|---|---|---|---|
| Single agent | One agent does every step in order | No coordination cost | Slow, one long context |
| Sequential | Order -> Shipping -> Policy -> Inventory -> Payment -> Reviewer -> Verifier | Simple, each step sees the last | Total time is the sum of all steps |
| Parallel | All 5 specialists at once -> Reviewer -> Verifier | Fastest start | Each agent fetches the order itself, repeated tool calls |
| **Hybrid (main)** | Order first -> 4 checks in parallel -> Reviewer -> Verifier | Fast with no repeated calls | Slightly more complex graph |

**Why hybrid:** every check needs the order's ID, item and dates, so the order comes first. Shipping, policy, inventory and payment don't depend on each other, so they run together. The reviewer needs all the evidence, so it waits for them, and the verifier goes last.

## 4. How agents communicate: shared memory, not A2A
We use a blackboard design. Every agent reads and writes one shared `CaseState` in LangGraph instead of messaging other agents. Each agent returns only the keys it adds. `outputs`, `tool_calls` and `errors` are `Annotated[list, operator.add]`, so when four agents finish at once their results are appended, not overwritten. The verifier writes `verifier_feedback` into the state, and the reviewer reads it on its retry.

We chose shared state over a formal agent-to-agent protocol because all agents run in one process. One shared object is simpler, faster, and every step can be traced.

## 5. Stopping loops
| Guard | What it does |
|---|---|
| Verifier loop cap (`MAX_TRIES = 2`) | First decision + one retry. Rejected twice -> escalate to a human |
| Retry must change | If the retry gives the same decision the verifier already rejected, escalate instead of looping |
| LangGraph `recursion_limit = 15` | Hard stop for any graph run. If hit, the case escalates instead of crashing |
| LLM retries capped | A failing LLM call is retried a fixed number of times, then the case escalates |

## 6. Reliability
| Failure | What the system does |
|---|---|
| Tool error or timeout (10 s) | Retry 2 times, then mark the evidence `missing` |
| Tool data missing required fields | Treated as a failure, so the case escalates |
| Key evidence missing | Money or shipping decisions are blocked and escalated, with a clear reason |
| No order ID | Skip the checks, ask the customer for it (`ask_info`) |
| LLM busy or failing | Groq (`openai/gpt-oss-120b`) by default; Gemini backup only when `LLM_FALLBACK=on` |
| Any crash inside a graph | Caught, logged, and escalated. The run never dies |

Every recommendation has `needs_human=True`. The system only recommends; a human approves.

## 7. Logging
Every run appends one line to `logs/runs.jsonl`: the input case, which agents ran, every tool call with its time and error, the verifier's feedback, the final decision and the run time. The demo UI shows these logs, so any decision can be traced step by step.

## 8. Benchmark
25 cases from `data/cases.json` (simple, medium and hard, including expired windows, lost parcels, missing data and prompt injection), each run in all four modes with temperature 0.

| Mode | Accuracy % | Avg seconds | Avg tool calls | Avg AI calls | Escalated % | Crashes |
|---|---|---|---|---|---|---|
| single | 36 | 22.7 | 6.6 | 2.9 | 44 | 0 |
| sequential | 40 | 33.3 | 6.1 | 2.7 | 48 | 0 |
| parallel | 24 | 122.8 | 7.6 | 1.8 | 88 | 0 |
| hybrid | 28 | 214.3 | 5.8 | 1.8 | 100 | 0 |

The dataset expects 28% of cases to be escalated. Earlier 10-case pilot (fresh API quota): hybrid 100% accuracy, 10.1 s per case, 3.1 AI calls.

**What the numbers show:** On paper sequential is most accurate (40%) and single is fastest (22.7 s). But the parallel and hybrid scores are not a fair verdict on those designs. They ran last, after the free Groq account had used its 200,000 tokens/day cap for `openai/gpt-oss-120b` (Groq returned `429 ... tokens per day (TPD): Limit 200000, Used 199911`). Their AI calls kept failing, the graph caught the crash, and the case was sent to a human. That is why their escalation rate (88-100%) is far above the expected 28%: hybrid's 28% accuracy is only the 7 cases that should be escalated anyway. When quota was available (the pilot), hybrid was the best design.

**Error analysis (eval/diagnose.py on logs/runs.jsonl):**
- Rate limit: 15 parallel and 45 hybrid runs ended with "The AI kept failing", plus 7 parallel connection errors. All were caught: 0 crashes, every one escalated safely.
- Data: orders ORD-1006, 1009, 1010, 1016 to 1020 stored `category` only inside `items`. `get_order` flagged them incomplete, so CASE-016 to 020 got `ask_info` in single and sequential. Fixed afterwards with `scripts/fix_categories.py`, not yet re-benchmarked.
- Agent logic: single and sequential escalated several clear cases (CASE-003, 008, 010, 015, 023, 025), and twice called `check_return_policy` without `days_since_delivery`. The verifier asked for a retry 5-6 times per mode.

**Update: rerun on openai/gpt-oss-20b (fresh daily quota, category fix and LLM retry changes included).** All 25 cases finished in both modes with 0 crashes. Hybrid scored 56% vs single 48%, was faster (23.0 s vs 27.3 s per case), used fewer AI calls (3.8 vs 4.0) and escalated less (60% vs 72%). With enough token budget, hybrid is the better design, which matches the pilot. The single agent is still a fair choice when the budget is very tight.

## 9. When a single agent is enough
With a limited API budget, the single agent is the practical choice: it was the fastest (22.7 s) and almost as accurate as sequential (36% vs 40%). Each extra agent spends tokens, and on a free tier that budget runs out. Multi-agent designs pay off only when the budget is there. In the pilot, hybrid's parallel checks and verifier gave the best answers on cases with conflicting evidence, such as a carrier saying "delivered" while the customer says it never arrived. Every design failed safe: rate limits and crashes led to escalation, never to a wrong refund.

## 10. Limits and next steps
- Tools and data are simulated; a real store would need live APIs and auth.
- The free LLM tier caps each account at 200K tokens a day. A full 4-mode, 25-case run needs more than that, so the next run should use a paid tier.
- `agents/llm.py` now allows at most 2 AI calls at once and retries 5 times (30 s apart). The category data fix and these changes have not been re-benchmarked yet.
- Next: let the verifier ask a specific agent to re-check, instead of only the reviewer.
