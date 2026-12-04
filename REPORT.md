# TeamFlow: Final Report

TeamFlow is a multi-agent system for e-commerce support complaints (refunds, replacements, lost parcels). It compares four designs on the same 25 test cases: one agent, a sequential team, a parallel team and a hybrid team. Every decision is only a recommendation; a human approves it.

## Final results (openai/gpt-oss-20b, 25 cases, fresh run)

| mode | cases | accuracy % | avg seconds | avg tool calls | avg AI calls | escalated % | crashes |
|---|---|---|---|---|---|---|---|
| single | 25 | 48 | 27.3 | 8.0 | 4.0 | 72 | 0 |
| hybrid | 25 | 56 | 23.0 | 8.0 | 3.8 | 60 | 0 |

Hybrid beats the single agent by 8 points, is about 4 seconds faster per case, uses fewer AI calls, escalates less, and had 0 crashes.

Why a second model: on gpt-oss-120b, the parallel and hybrid runs hit Groq's free daily token limit (200K per day) and crashed partway. gpt-oss-20b has its own daily limit on the same account, so both modes finished all 25 cases. The earlier 4-mode table below is the 120b run, kept for the full comparison.

## Safety and limits

- Unsafe actions in the 120b run (refunding or shipping when it should not): single 3 (CASE-001, CASE-021, CASE-022), sequential 2, parallel 0, hybrid 0. Only hybrid caught CASE-017 (impossible dates).
- Token usage is logged only for the single-agent baseline (scripts/cost_per_success.py). Multi-agent token counts are not logged yet, so cost is compared by AI calls per case.

## Results (25 cases, Groq `openai/gpt-oss-120b`, temperature 0)

| Mode | Accuracy % | Avg seconds | Avg tool calls | Avg AI calls | Escalated % | Crashes |
|---|---|---|---|---|---|---|
| single | 36 | 22.7 | 6.6 | 2.9 | 44 | 0 |
| sequential | 40 | 33.3 | 6.1 | 2.7 | 48 | 0 |
| parallel | 24 | 122.8 | 7.6 | 1.8 | 88 | 0 |
| hybrid | 28 | 214.3 | 5.8 | 1.8 | 100 | 0 |

The parallel and hybrid runs hit Groq's free limit of 200,000 tokens per day partway through. After that, their AI calls failed, and the system escalated each case to a human instead of guessing. That kept crashes at 0, but it pulled their accuracy down. In the 10-case pilot, run with a fresh quota, hybrid scored 100%. Full analysis: section 8 of `docs/report_system.md`.

## Key findings
- **Fails safe:** 0 crashes in 100 runs. Every tool or AI error was caught and became an escalation to a human.
- **Cost matters:** each extra agent spends tokens. With enough budget (the gpt-oss-20b rerun), hybrid beats single (56% vs 48%) and is faster. On a very tight budget, the single agent is still a fair choice.
- **Data quality matters:** 8 orders were missing a top-level `category`, which made 5 cases ask for more info. This is fixed in `scripts/fix_categories.py`.
- **Token usage:** measured for the single-agent baseline (`scripts/cost_per_success.py`). The multi-agent modes report AI calls and tool calls instead; per-agent token logging is the next step.

## Parts of the report
| Part | Owner | File |
|---|---|---|
| System design, orchestration, reliability, benchmark | Devansh Agarwal | `docs/report_system.md` |
| Tools, fault injection, 25 test cases | Nabh Shivhare | `docs/report_tools.md`, `docs/dataset.md` |
| LLM agents and prompts | Chaitanya Dive | `docs/report_agents.md` |
| Shared state contract | Team | `docs/contracts.md` |
| Workflow and dependency diagrams | Devansh Agarwal | `docs/workflow.md` |

## Reproduce
See `README.md`. The short version: `python -m eval.benchmark --dataset` to run the benchmark, and `streamlit run app.py` for the demo (it replays saved results and makes no AI calls).

## Documents

| File | What it covers |
|---|---|
| docs/workflow.md | Workflow diagram (Mermaid): how agents hand off work in each mode |
| docs/contracts.md | Agent roles, tools and hand-off schemas |
| docs/report_agents.md | How each agent works |
| docs/report_tools.md | The tools the agents call |
| docs/report_system.md | System design, limits and trade-offs |
| docs/dataset.md | The 25 test cases and their labels |
| docs/baseline_notes.md | Notes on the single-agent baseline |
| docs/analysis.md | Failure analysis: unsafe actions, per-case misses, what hybrid caught |
| eval/results.md | Latest benchmark table |
| results/sample_trace.jsonl | 3 real run logs: every agent, tool call, verifier feedback and final decision |