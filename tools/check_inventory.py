from tools._data import load_json, ok, err
from tools.faults import faultable

INVENTORY = load_json("inventory.json")


@faultable("check_inventory")
def check_inventory(sku: str) -> dict:
    if sku not in INVENTORY:
        return err("not_found", f"SKU {sku} not found")
    return ok({"sku": sku, **INVENTORY[sku]})