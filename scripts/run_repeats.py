import json
import sys
import time
from pathlib import Path

from agents.guardrails import grounding_flags
from agents.run_agent import run_agent
from tools.faults import case_faults

ROOT = Path(__file__).resolve().parent.parent


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    with open(ROOT / "data" / "cases.json", encoding="utf-8") as f:
        cases = json.load(f)

    for run in range(1, runs + 1):
        results = []
        correct = 0
        print(f"\n=== Run {run} of {runs} ===")
        for case in cases:
            with case_faults(case):
                r = run_agent(case)
            r["expected"] = case["expected_resolution"]
            r["correct"] = r["resolution"] == case["expected_resolution"]
            r["flags"] = grounding_flags(r)
            r["run"] = run
            correct += r["correct"]
            results.append(r)
            mark = "OK  " if r["correct"] else "FAIL"
            fb = " (FALLBACK)" if r.get("fallback_used") else ""
            print(f"{mark} {case['case_id']}: got={r['resolution']} "
                  f"expected={case['expected_resolution']} "
                  f"latency={r['latency_s']}s{fb}")
            time.sleep(4)  # stay under per-minute rate limits

        out = ROOT / "results" / f"baseline_run{run}.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print(f"Run {run}: {correct}/{len(cases)} correct. Saved {out.name}")


if __name__ == "__main__":
    main()