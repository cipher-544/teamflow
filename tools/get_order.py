from tools._data import load_json, ok, err
from tools.faults import faultable

ORDERS = load_json("orders.json")


@faultable("get_order")
def get_order(order_id: str) -> dict:
    if order_id not in ORDERS:
        return err("not_found", f"Order {order_id} not found")
    return ok(ORDERS[order_id])