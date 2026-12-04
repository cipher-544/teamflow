import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "cases.json"
ALLOWED = {"full_refund", "partial_refund", "replacement",
           "reship", "reject_request", "escalate_to_human"}


def main():
    case_id, label = sys.argv[1], sys.argv[2]
    if label not in ALLOWED:
        sys.exit(f"'{label}' is not an allowed resolution")
    with open(DATA, encoding="utf-8") as f:
        cases = json.load(f)
    for c in cases:
        if c["case_id"] == case_id:
            print(f"{case_id}: {c['expected_resolution']} -> {label}")
            c["expected_resolution"] = label
            break
    else:
        sys.exit(f"{case_id} not found")
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(cases, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    main()