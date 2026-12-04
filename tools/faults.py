import functools
import os
import time
from contextlib import contextmanager

_ACTIVE_FAULTS = {}
_LATENCY_S = float(os.environ.get("TOOL_LATENCY_S", "0"))


def set_fault(tool_name: str, fault_type: str) -> None:
    """fault_type: 'timeout', 'server_error' or 'incomplete'"""
    _ACTIVE_FAULTS[tool_name] = fault_type


def clear_faults() -> None:
    _ACTIVE_FAULTS.clear()


def set_latency(seconds: float) -> None:
    global _LATENCY_S
    _LATENCY_S = float(seconds)


@contextmanager
def case_faults(case: dict):
    """Turn on the faults a case declares, and always turn them off afterwards."""
    clear_faults()
    for tool_name, fault_type in case.get("faults", {}).items():
        set_fault(tool_name, fault_type)
    try:
        yield
    finally:
        clear_faults()


def faultable(tool_name: str):
    """Decorator: adds simulated delay and failures to a tool."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if _LATENCY_S > 0:
                time.sleep(_LATENCY_S)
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