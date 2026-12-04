# TeamFlow: Final Report

TeamFlow is a multi-agent system for e-commerce support complaints (refunds, replacements, lost parcels). It compares four designs on the same 25 test cases: one agent, a sequential team, a parallel team and a hybrid team. Every decision is only a recommendation; a human approves it.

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
- **Cost matters:** each extra agent spends tokens. On a free tier, the single agent is the practical choice.
- **Data quality matters:** 8 orders were missing a top-level `category`, which made 5 cases ask for more info. This is fixed in `scripts/fix_categories.py`.

## Parts of the report
| Part | Owner | File |
|---|---|---|
| System design, orchestration, reliability, benchmark | Devansh Agarwal | `docs/report_system.md` |
| Tools, fault injection, 25 test cases | Nabh Shivhare | `docs/report_tools.md`, `docs/dataset.md` |
| LLM agents and prompts | Chaitanya Dive | `docs/report_agents.md` |
| Shared state contract | Team | `docs/contracts.md` |

## Reproduce
See `README.md`. The short version: `python -m eval.benchmark --dataset` to run the benchmark, and `streamlit run app.py` for the demo (it replays saved results and makes no AI calls).
