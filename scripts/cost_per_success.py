import json
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / "results"

for fp in sorted(RES.glob("baseline_run*.json")):
    with open(fp, encoding="utf-8") as f:
        rows = json.load(f)
    ok = sum(r["correct"] for r in rows)
    tokens = sum(r["tokens_in"] + r["tokens_out"] for r in rows)
    secs = sum(r["latency_s"] for r in rows)
    calls = sum(r["tool_calls"] for r in rows)
    print(f"{fp.name}: correct={ok}/{len(rows)}  "
          f"tokens per correct={tokens / ok:.0f}  "
          f"seconds per correct={secs / ok:.1f}  "
          f"tool calls per correct={calls / ok:.1f}")