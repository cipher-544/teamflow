from datetime import date
from tools._data import load_json, ok, err, SIMULATED_TODAY
from tools.faults import faultable

SHIPMENTS = load_json("shipments.json")


@faultable("get_shipment_status")
def get_shipment_status(order_id: str) -> dict:
    shipment = SHIPMENTS.get(order_id)
    if shipment is None:
        return err("not_found", f"No shipment for {order_id}")
    data = dict(shipment)
    if shipment["delivered_date"]:
        delivered = date.fromisoformat(shipment["delivered_date"])
        today = date.fromisoformat(SIMULATED_TODAY)
        data["days_since_delivery"] = (today - delivered).days
    else:
        data["days_since_delivery"] = None
    return ok(data)