# eval/diagnose.py
# Why did a case go wrong? Reads the benchmark cache + logs/runs.jsonl.
# Run from the repo root:   python -m eval.diagnose
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "eval" / "cache"
LOG = ROOT / "logs" / "runs.jsonl"
MODES = ["single", "sequential", "parallel", "hybrid"]
LABEL_TO_OK = {"replacement": "replace", "full_refund": "refund", "partial_refund": "partial_refund",
               "reject_request": "reject", "reship": "ship_missing_item",
               "escalate_to_human": "escalate"}

cases = json.loads((ROOT / "data" / "cases.json").read_text(encoding="utf-8"))

# 1) every case: expected vs what each mode said
print("\n=== 1. Decisions (x = wrong) ===")
print(f"{'case':9} {'expected':18}" + "".join(f"{m:20}" for m in MODES))
for c in cases:
    exp = LABEL_TO_OK.get(c["expected_resolution"], "?")
    line = f"{c['case_id']:9} {exp:18}"
    for m in MODES:
        f = CACHE / f"{c['case_id']}_{m}.json"
        if not f.exists():
            line += f"{'-':20}"
            continue
        r = json.loads(f.read_text())
        mark = "  " if r.get("correct") else "x "
        line += f"{mark + str(r.get('decision')):20}"
    print(line)

# 2) what errors happened inside the runs, per mode
print("\n=== 2. Errors inside runs (from logs/runs.jsonl) ===")
if not LOG.exists():
    print("no logs/runs.jsonl found")
else:
    per_mode = collections.defaultdict(collections.Counter)
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        texts = list(r.get("errors") or [])
        for tc in r.get("tool_calls") or []:
            if isinstance(tc, dict) and tc.get("error"):
                texts.append(f"tool {tc.get('tool')}: {tc.get('error')}")
        for t in texts:
            t = str(t)
            low = t.lower()
            if "429" in low or "rate" in low or "quota" in low or "tokens per" in low:
                key = "RATE LIMIT"
            elif "verify_failed" in low:
                key = "verify_failed (verifier said retry)"
            elif "timeout" in low:
                key = "TIMEOUT"
            elif "json" in low or "parse" in low or "validation" in low:
                key = "BAD AI OUTPUT (json/validation)"
            else:
                key = re.sub(r"\d+", "N", t)[:70]
            per_mode[r.get("mode")][key] += 1
    for m in MODES:
        print(f"\n[{m}]")
        if not per_mode[m]:
            print("  no errors")
        for k, n in per_mode[m].most_common(8):
            print(f"  {n:4}  {k}")

# 3) why did hybrid escalate? the reason text of each escalation
print("\n=== 3. Hybrid escalation reasons (latest run per case) ===")
if LOG.exists():
    latest = {}
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("mode") == "hybrid":
                latest[r.get("case_id")] = r
    for cid, r in sorted(latest.items()):
        rec = r.get("recommendation") or {}
        if rec.get("decision") == "escalate":
            print(f"{cid}: {str(rec.get('reason'))[:150]}")