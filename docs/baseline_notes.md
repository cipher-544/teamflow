# Baseline Notes

## Run settings
- Provider (LLM_PROVIDER): gemini (auto = Groq is used only if Gemini fails)
- Model: gemini-3.5-flash-lite (agents/single_agent.py, line 13)
- Temperature: 0 (same answer every run)
- Tool delay (TOOL_LATENCY_S): 0.5 seconds

Other fixed settings:
- Simulated today: 2026-11-28 (tools/_data.py)
- Pause between cases: 4 seconds (scripts/run_baseline.py), to stay under the free-tier limit
