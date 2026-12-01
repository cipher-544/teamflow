# Test with:  python -m reliability
# Every tool call goes through call_tool: timeout + 2 retries, never crashes.
# Also understands Member 2's tools, which return {"ok": True, "data": ...}
# or {"ok": False, "error": {"type": ..., "message": ...}} instead of raising.
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FTimeout
from schemas import ToolCall

_pool = ThreadPoolExecutor(max_workers=8)

# Errors worth trying again. "not_found" or "invalid_input" won't fix themselves.
RETRYABLE = {"timeout", "server_error"}


def call_tool(fn, retries=2, timeout_s=10, **args) -> ToolCall:
    last_err = None
    for attempt in range(retries + 1):          # 1 try + 2 retries
        t0 = time.perf_counter()
        try:
            out = _pool.submit(fn, **args).result(timeout=timeout_s)
            ms = (time.perf_counter() - t0) * 1000

            # Member 2's style: {"ok": ..., "data" | "error": ...}
            if isinstance(out, dict) and "ok" in out:
                if out["ok"]:
                    return ToolCall(tool=fn.__name__, args=args, ok=True,
                                    output=out.get("data"), ms=ms)
                e = out.get("error") or {}
                last_err = f"{e.get('type', 'error')}: {e.get('message', '')}"
                if e.get("type") not in RETRYABLE:
                    break                        # no point retrying
            else:
                # Plain tool that just returns its data
                return ToolCall(tool=fn.__name__, args=args, ok=True,
                                output=out, ms=ms)
        except FTimeout:
            last_err = f"timeout after {timeout_s}s"
        except Exception as e:
            last_err = str(e)
        if attempt < retries:
            time.sleep(0.5 * (attempt + 1))     # small wait before retry
    return ToolCall(tool=fn.__name__, args=args, ok=False, error=last_err)


if __name__ == "__main__":
    # 1) Fails twice, works on the 3rd try -> ok=True
    tries = {"n": 0}
    def flaky_tool(order_id):
        tries["n"] += 1
        if tries["n"] < 3:
            raise RuntimeError("server busy")
        return {"order_id": order_id, "status": "found"}

    # 2) Always fails -> ok=False
    def broken_tool(order_id):
        raise RuntimeError("shipping API down")

    # 3) Too slow -> timeout, ok=False
    def slow_tool(order_id):
        time.sleep(2)
        return {"order_id": order_id}

    # 4) Member 2 style: says ok=False, not_found -> no retry
    def m2_missing(order_id):
        return {"ok": False, "error": {"type": "not_found",
                                       "message": f"Order {order_id} not found"}}

    # 5) Member 2 style: ok=True -> output is just the data
    def m2_found(order_id):
        return {"ok": True, "data": {"order_id": order_id, "item": "Headphones"}}

    r1 = call_tool(flaky_tool, order_id="ORD1")
    print("flaky  :", r1.ok, "| tries:", tries["n"], "|", r1.output)
    r2 = call_tool(broken_tool, order_id="ORD1")
    print("broken :", r2.ok, "|", r2.error)
    r3 = call_tool(slow_tool, timeout_s=1, retries=1, order_id="ORD1")
    print("slow   :", r3.ok, "|", r3.error)
    r4 = call_tool(m2_missing, order_id="ORD9")
    print("missing:", r4.ok, "|", r4.error)
    r5 = call_tool(m2_found, order_id="ORD-1001")
    print("found  :", r5.ok, "|", r5.output)