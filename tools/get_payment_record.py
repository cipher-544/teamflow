from tools._data import load_json, ok, err
from tools.faults import faultable

PAYMENTS = load_json("payments.json")


@faultable("get_payment_record")
def get_payment_record(order_id: str) -> dict:
    if order_id not in PAYMENTS:
        return err("not_found", f"No payment record for {order_id}")
    return ok(PAYMENTS[order_id])