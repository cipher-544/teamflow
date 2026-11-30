# Usage:  python run.py --case C01 --mode hybrid
#         modes: single, sequential, parallel, hybrid
import argparse
from graph.run import run, MODES, SAMPLE_CASES


def main():
    p = argparse.ArgumentParser(description="TeamFlow: resolve a support case")
    p.add_argument("--case", default="C01", help="case ID, e.g. C01")
    p.add_argument("--mode", default="sequential", choices=MODES)
    args = p.parse_args()

    case = SAMPLE_CASES.get(args.case)
    if case is None:
        print(f"Unknown case {args.case}. Try one of: {list(SAMPLE_CASES)}")
        return

    result = run(case, args.mode)
    rec = result["recommendation"]

    print(f"Case {args.case} | mode: {args.mode}")
    print("Decision:", rec.decision)
    print("Reason:  ", rec.reason)
    for o in result["outputs"]:
        print("  -", o.agent, ":", o.finding)
    print("Verified:", result["verified"])


if __name__ == "__main__":
    main()