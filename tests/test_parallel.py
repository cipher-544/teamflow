import time
from concurrent.futures import ThreadPoolExecutor

from tools.check_inventory import check_inventory
from tools.faults import set_latency
from tools.get_payment_record import get_payment_record
from tools.get_shipment_status import get_shipment_status


def test_tools_can_run_in_parallel():
    set_latency(0.3)
    try:
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [
                pool.submit(get_shipment_status, "ORD-1001"),
                pool.submit(check_inventory, "SKU-HEAD-01"),
                pool.submit(get_payment_record, "ORD-1001"),
            ]
            results = [f.result() for f in futures]
        elapsed = time.perf_counter() - start
    finally:
        set_latency(0)
    assert all(r["ok"] for r in results)
    assert elapsed < 0.8   # three sequential calls would take about 0.9s