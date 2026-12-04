import collections
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "n/a"


def main():
    with open(ROOT / "data" / "cases.json", encoding="utf-8") as f:
        cases = {c["case_id"]: c for c in json.load(f)}

    files = sorted(RES.glob("baseline_run*.json"))
    if not files:
        raise SystemExit("No baseline_run*.json files found. Run run_repeats first.")
    runs = []
    for fp in files:
        with open(fp, encoding="utf-8") as f:
            runs.append(json.load(f))
    rows = [r for run in runs for r in run]

    print("== Accuracy per run ==")
    for fp, run in zip(files, runs):
        print(f"  {fp.name}: {pct(sum(r['correct'] for r in run), len(run))}")

    def by(keyfunc, title):
        groups = collections.defaultdict(list)
        for r in rows:
            for k in keyfunc(r):
                groups[k].append(r["correct"])
        print(f"\n== {title} ==")
        for k, v in sorted(groups.items()):
            print(f"  {k:28s} {pct(sum(v), len(v))}")

    by(lambda r: [cases[r["case_id"]]["difficulty"]], "Accuracy by difficulty")
    by(lambda r: cases[r["case_id"]]["tags"], "Accuracy by tag")

    per_case = collections.defaultdict(list)
    for r in rows:
        per_case[r["case_id"]].append(r)

    always_right, always_wrong, flaky = [], [], []
    for cid, rs in sorted(per_case.items()):
        n_ok = sum(r["correct"] for r in rs)
        if n_ok == len(rs):
            always_right.append(cid)
        elif n_ok == 0:
            always_wrong.append(cid)
        else:
            flaky.append(cid)

    print("\n== Consistency across runs ==")
    print(f"  Always correct ({len(always_right)}): {', '.join(always_right)}")
    print(f"  Always wrong   ({len(always_wrong)}): {', '.join(always_wrong)}")
    print(f"  Flaky          ({len(flaky)}): {', '.join(flaky)}")

    print("\n== Wrong answers (what the agent said instead) ==")
    for cid in always_wrong + flaky:
        said = collections.Counter(r["resolution"] for r in per_case[cid]
                                   if not r["correct"])
        print(f"  {cid}: expected {cases[cid]['expected_resolution']}, got {dict(said)}")

    def avg(key):
        return statistics.mean(r[key] for r in rows)

    print("\n== Cost and speed (average per case) ==")
    print(f"  latency_s:   {avg('latency_s'):.1f}")
    print(f"  tool_calls:  {avg('tool_calls'):.1f}")
    print(f"  tokens_in:   {avg('tokens_in'):.0f}")
    print(f"  tokens_out:  {avg('tokens_out'):.0f}")

    no_decision = sum(r["resolution"] == "no_decision" for r in rows)
    errors = sum(bool(r.get("error")) for r in rows)
    fallbacks = sum(bool(r.get("fallback_used")) for r in rows)
    flagged = sum(bool(r.get("flags")) for r in rows)
    print("\n== Problems ==")
    print(f"  no_decision: {no_decision}   api errors: {errors}   fallbacks used: {fallbacks}")
    print(f"  flagged (suspected hallucination): {pct(flagged, len(rows))}")

    print("\n== Where the single agent looks strong (simple and always right) ==")
    for cid in always_right:
        if cases[cid]["difficulty"] == "simple":
            lat = statistics.mean(r["latency_s"] for r in per_case[cid])
            print(f"  {cid}: avg latency {lat:.1f}s")

    summary = {
        "runs": len(runs),
        "accuracy_per_run": [sum(r["correct"] for r in run) / len(run) for run in runs],
        "always_right": always_right,
        "always_wrong": always_wrong,
        "flaky": flaky,
        "avg_latency_s": avg("latency_s"),
        "avg_tool_calls": avg("tool_calls"),
        "avg_tokens_in": avg("tokens_in"),
        "avg_tokens_out": avg("tokens_out"),
        "no_decision": no_decision,
        "flagged": flagged,
    }
    with open(RES / "baseline_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("\nSaved results/baseline_summary.json")


if __name__ == "__main__":
    main()