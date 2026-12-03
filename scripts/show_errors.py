"""Shows WHY saved runs failed, from the 'error' field. No API calls.

Run:  python -m scripts.show_errors
"""
import glob
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for f in sorted(glob.glob(str(ROOT / "results" / "baseline_run*.json"))):
    rows = json.load(open(f, encoding="utf-8"))
    errors = Counter(str(r.get("error"))[:200] for r in rows)
    first = rows[0]
    print(f"\n{Path(f).name}  provider={first.get('provider')}  "
          f"model={first.get('model')}  fallback_used={first.get('fallback_used')}")
    for err, n in errors.most_common(3):
        print(f"  {n} cases: {err}")

