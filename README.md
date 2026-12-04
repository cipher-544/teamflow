# TeamFlow

A multi-agent system that resolves e-commerce support cases. Specialist AI agents check the order, shipping, return policy, inventory and payment, a reviewer recommends a resolution, and a verifier double-checks it. A human always approves the final answer.

We compare four designs on the same 25 test cases: **single agent, sequential, parallel and hybrid**.

## Quick start

```
git clone https://github.com/cipher-544/teamflow
cd teamflow
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Create a file called `.env` in the main folder:

```
GROQ_API_KEY #optional api
GROQ_MODEL=openai/gpt-oss-20b    # model used for the final results
GEMINI_API_KEY
LLM_FALLBACK=off                 # "on" = switch to Gemini when Groq is busy
```

## Run it

| What | Command |
|---|---|
| One case from the terminal | `python run.py --case C01 --mode hybrid` |
| Demo UI in the browser | `streamlit run app.py` |
| Full benchmark (4 modes x 25 cases) | `python -m eval.benchmark --dataset` |
| Quick benchmark (3 cases) | `python -m eval.benchmark --quick` |

Modes: `single`, `sequential`, `parallel`, `hybrid`.

## Project layout

| Folder / file | What's in it |
|---|---|
| `agents/real.py` | The 7 agents used by every mode |
| `graph/` | The LangGraph designs (sequential, parallel, hybrid) and the verifier loop |
| `graph/run.py` | Runs any mode, stops runaway loops, writes the run log |
| `tools/` | Simulated tools: order, shipment, policy, inventory, payment |
| `data/` | Orders, shipments, inventory, payments and the 25 test cases |
| `schemas.py` | The shared `CaseState` and output formats |
| `reliability.py` | Timeouts and retries for every tool call |
| `eval/` | Benchmark script and results |
| `logs/runs.jsonl` | One line per run: input, tool calls, final decision (created when you run) |
| `app.py` | Streamlit demo |
| `docs/workflow.md` | Workflow and agent dependency diagrams |
| `docs/` | Contracts, dataset card, report parts |

## How it works (short)

All agents share one `CaseState` object (a blackboard), not messages between agents. The **hybrid** design fetches the order first, runs the four independent checks in parallel, then the reviewer decides and the verifier checks. If the verifier rejects twice, or the retry repeats the same rejected answer, the case goes to a human. Full details: `docs/report_system.md`.

## Team

| Member | Role |
|---|---|
| Devansh Agarwal | Tech lead, orchestration, graphs, reliability, UI, benchmark |
| Nabh Shivhare | Tools, data, dataset, single-agent baseline |
| Chaitanya Dive | LLM agents, prompts, guardrails, verifier |
| Prakshal mehta | case study and data analysis |
