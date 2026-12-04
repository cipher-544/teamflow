import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    run_file, case_id = sys.argv[1], sys.argv[2]
    with open(ROOT / "results" / run_file, encoding="utf-8") as f:
        rows = json.load(f)
    r = next(x for x in rows if x["case_id"] == case_id)

    print(f"CASE {r['case_id']}   expected={r.get('expected')}   got={r['resolution']}   "
          f"correct={r.get('correct')}")
    print(f"latency={r['latency_s']}s  tool_calls={r['tool_calls']}  "
          f"tokens={r['tokens_in']}+{r['tokens_out']}\n")
    for t in r["trace"]:
        print(f"Step {t['step']}: {t['tool']}({json.dumps(t['input'])})")
        if "output" in t:
            print(f"   -> {json.dumps(t['output'])[:200]}")
    print(f"\nReasoning: {r['reasoning']}")
    print(f"Unresolved: {r['unresolved']}")
    print(f"Flags: {r.get('flags')}")


if __name__ == "__main__":
    main()