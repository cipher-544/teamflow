import json
import time
from pathlib import Path
from tools.faults import case_faults

from agents.run_agent import run_agent

ROOT = Path(__file__).resolve().parent.parent


def main():
    cases = json.load(open(ROOT / "data" / "cases.json", encoding="utf-8"))
    results = []
    correct = 0

    for case in cases:
        with case_faults(case):  # turns on this case's faults, then off
            r = run_agent(case)
        r["expected"] = case["expected_resolution"]
        r["correct"] = r["resolution"] == case["expected_resolution"]
        correct += r["correct"]
        results.append(r)
        mark = "OK  " if r["correct"] else "FAIL"
        print(f"{mark} {case['case_id']}: got={r['resolution']} "
              f"expected={case['expected_resolution']} "
              f"tools={r['tool_calls']} latency={r['latency_s']}s "
              f"[{r['provider']}{' (fallback)' if r['fallback_used'] else ''}]")
        time.sleep(4)  # stay under per-minute rate limits

    print(f"\nAccuracy: {correct}/{len(cases)}")

    out = ROOT / "results" / "baseline_results.json"
    json.dump(results, open(out, "w", encoding="utf-8"), indent=2)
    print(f"Saved to {out}")


if __name__ == "__main__":
    main()
