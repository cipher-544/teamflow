"""Quick health check of every saved baseline run. No API calls.

Run:  python -m scripts.check_runs
"""
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

files = sorted(glob.glob(str(ROOT / "results" / "baseline_run*.json")))
if not files:
    print("No results/baseline_run*.json files found.")
for f in files:
    rows = json.load(open(f, encoding="utf-8"))
    if isinstance(rows, dict):
        rows = rows.get("results", [])
    correct = sum(1 for r in rows if r.get("correct") is True
                  or r.get("resolution") == r.get("expected"))
    no_dec = sum(1 for r in rows if r.get("resolution") in (None, "", "no_decision"))
    no_tools = sum(1 for r in rows if not r.get("tool_calls"))
    print(f"{Path(f).name}: {len(rows)} cases | correct {correct} | "
          f"no_decision {no_dec} | zero tool calls {no_tools}")
if files:
    first = json.load(open(files[0], encoding="utf-8"))
    first = first.get("results", first) if isinstance(first, dict) else first
    if first:
        print("Keys in one result:", ", ".join(first[0].keys()))
