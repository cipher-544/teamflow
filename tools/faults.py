import functools

_ACTIVE_FAULTS = {}   # e.g. {"get_shipment_status": "timeout"}


def set_fault(tool_name: str, fault_type: str) -> None:
    """fault_type: 'timeout', 'server_error' or 'incomplete'"""
    _ACTIVE_FAULTS[tool_name] = fault_type


def clear_faults() -> None:
    _ACTIVE_FAULTS.clear()


def faultable(tool_name: str):
    """Decorator: makes a tool fail on demand."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            fault = _ACTIVE_FAULTS.get(tool_name)
            if fault == "timeout":
                return {"ok": False, "error": {"type": "timeout",
                        "message": f"{tool_name} timed out"}}
            if fault == "server_error":
                return {"ok": False, "error": {"type": "server_error",
                        "message": f"{tool_name} returned HTTP 500"}}
            result = fn(*args, **kwargs)
            if fault == "incomplete" and result["ok"]:
                keys = list(result["data"])
                result = {"ok": True,
                          "data": {k: result["data"][k] for k in keys[: len(keys) // 2]}}
            return result
        return wrapper
    return decorator