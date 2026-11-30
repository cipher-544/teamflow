# Test with:  python -m reliability
# Every tool call goes through call_tool: timeout + 2 retries, never crashes.
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FTimeout
from schemas import ToolCall

_pool = ThreadPoolExecutor(max_workers=8)


def call_tool(fn, retries=2, timeout_s=10, **args) -> ToolCall:
    last_err = None
    for attempt in range(retries + 1):          # 1 try + 2 retries
        t0 = time.perf_counter()
        try:
            out = _pool.submit(fn, **args).result(timeout=timeout_s)
            return ToolCall(tool=fn.__name__, args=args, ok=True, output=out,
                            ms=(time.perf_counter() - t0) * 1000)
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

    r1 = call_tool(flaky_tool, order_id="ORD1")
    print("flaky :", r1.ok, "| tries:", tries["n"], "|", r1.output)
    r2 = call_tool(broken_tool, order_id="ORD1")
    print("broken:", r2.ok, "|", r2.error)
    r3 = call_tool(slow_tool, timeout_s=1, retries=1, order_id="ORD1")
    print("slow  :", r3.ok, "|", r3.error)