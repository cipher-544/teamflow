from agents.sample_data import CASES
from agents.pipeline import run_case

for case in CASES:
    rec, ver = run_case(case)
    print(case["id"], "| expected:", case["expected"], "| got:", rec.resolution, "| verified:", ver.approved)