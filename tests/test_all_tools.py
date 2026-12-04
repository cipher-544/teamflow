import pytest
from tools.get_order import get_order
from tools.get_shipment_status import get_shipment_status
from tools.check_inventory import check_inventory
from tools.get_payment_record import get_payment_record
from tools.check_return_policy import check_return_policy
from tools.faults import set_fault, clear_faults


@pytest.fixture(autouse=True)
def reset_faults():
    clear_faults()
    yield
    clear_faults()


def test_shipment_delivered():
    r = get_shipment_status("ORD-1001")
    assert r["ok"] and r["data"]["days_since_delivery"] == 2


def test_shipment_lost():
    r = get_shipment_status("ORD-1003")
    assert r["data"]["status"] == "lost"


def test_inventory_out_of_stock():
    r = check_inventory("SKU-WATCH-04")
    assert r["data"]["units_in_stock"] == 0


def test_payment_record():
    r = get_payment_record("ORD-1001")
    assert r["data"]["status"] == "completed"


def test_policy_defect_in_window():
    assert check_return_policy("electronics", 2, "damaged")["data"]["decision"] == "eligible"


def test_policy_change_of_mind_expired():
    assert check_return_policy("footwear", 115, "change_of_mind")["data"]["decision"] == "not_eligible"


def test_policy_delivered_but_not_received():
    assert check_return_policy("electronics", 10, "not_received")["data"]["decision"] == "needs_review"


def test_policy_bad_reason():
    assert check_return_policy("electronics", 2, "banana")["ok"] is False


def test_fault_timeout():
    set_fault("get_order", "timeout")
    r = get_order("ORD-1001")
    assert r["ok"] is False and r["error"]["type"] == "timeout"


def test_fault_cleared_restores_tool():
    set_fault("get_order", "timeout")
    clear_faults()
    assert get_order("ORD-1001")["ok"] is True


def test_fault_incomplete_drops_fields():
    full = get_order("ORD-1001")["data"]
    set_fault("get_order", "incomplete")
    partial = get_order("ORD-1001")["data"]
    assert len(partial) < len(full)