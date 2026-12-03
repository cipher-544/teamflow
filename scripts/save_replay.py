"""Copies the demo cases into results/replay/ so the UI can replay them
without calling any API.

Run:  python -m scripts.save_replay

For each demo case it uses the first run where the case was CORRECT.
It also saves one real failure (failure_example.json) to show honestly.
"""
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO_CASES = ["CASE-020", "CASE-021", "CASE-025"]  # change these if needed
OUT = ROOT / "results" / "replay"


def is_api_failure(r):
    return r.get("resolution") in (None, "", "no_decision") and not r.get("tool_calls")


def main():
    files = sorted(glob.glob(str(ROOT / "results" / "baseline_run*.json")))
    if not files:
        print("No results/baseline_run*.json files found.")
        return
    OUT.mkdir(parents=True, exist_ok=True)

    runs = [(Path(f).name, json.load(open(f, encoding="utf-8"))) for f in files]

    for cid in DEMO_CASES:
        chosen = None
        for name, rows in runs:
            r = next((x for x in rows if x.get("case_id") == cid), None)
            if r and r.get("correct"):
                chosen = (name, r)
                break
        if chosen is None:
            print(f"{cid}: not correct in any run. Pick another case.")
            continue
        name, r = chosen
        r["source_file"] = name
        json.dump(r, open(OUT / f"{cid}.json", "w", encoding="utf-8"), indent=2)
        print(f"{cid}: saved (correct in {name})")

    # One honest failure: a real wrong answer, not an API error
    for name, rows in runs:
        bad = next((x for x in rows if not x.get("correct") and not is_api_failure(x)), None)
        if bad:
            bad["source_file"] = name
            json.dump(bad, open(OUT / "failure_example.json", "w", encoding="utf-8"), indent=2)
            print(f"Failure example: {bad.get('case_id')} from {name}")
            break
    else:
        print("No real wrong answer found (only API errors or all correct).")

    print(f"Done. Files are in {OUT}")


if __name__ == "__main__":
    main()