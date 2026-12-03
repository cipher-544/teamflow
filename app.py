# TeamFlow demo UI
# Run:  streamlit run app.py
# This app makes NO AI/API calls. It only reads saved results and runs the
# local simulated tools, so the demo is free and gives the same output every time.
import csv
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
RESULTS_FILE = ROOT / "results" / "baseline_results.json"
CASES_FILE = ROOT / "data" / "cases.json"
BENCH_FILE = ROOT / "eval" / "results.csv"

st.set_page_config(page_title="TeamFlow", page_icon="📦", layout="wide")


# ---------- loading ----------
@st.cache_data
def load_cases():
    with open(CASES_FILE, encoding="utf-8") as f:
        return {c["case_id"]: c for c in json.load(f)}


@st.cache_data
def load_results():
    if not RESULTS_FILE.exists():
        return []
    with open(RESULTS_FILE, encoding="utf-8") as f:
        return json.load(f)


def as_bool(v):
    return v is True or str(v).lower() == "true"


def as_num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def as_list(v):
    """Saved fields are sometimes real lists and sometimes text like "[...]"."""
    if isinstance(v, list):
        return v
    if isinstance(v, str) and v.startswith("["):
        import ast
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return []
    return []


CASES = load_cases()
RESULTS = load_results()

# ---------- sidebar ----------
st.sidebar.title("📦 TeamFlow")
st.sidebar.caption("Multi-agent order-exception resolver")
page = st.sidebar.radio(
    "Go to",
    ["1. Overview", "2. Case replay", "3. Tools and faults", "4. Architectures"],
)
st.sidebar.divider()
st.sidebar.caption("Replay mode: no AI calls, no credits used.")


# ---------- 1. overview ----------
if page == "1. Overview":
    st.title("Single-agent baseline")
    if not RESULTS:
        st.error("results/baseline_results.json not found. Run the baseline first.")
        st.stop()

    n = len(RESULTS)
    right = sum(as_bool(r["correct"]) for r in RESULTS)
    model = RESULTS[0].get("model", "?")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Accuracy", f"{right}/{n}", f"{right / n:.0%}")
    c2.metric("Avg tool calls", f"{sum(as_num(r['tool_calls']) for r in RESULTS) / n:.1f}")
    c3.metric("Avg seconds", f"{sum(as_num(r['latency_s']) for r in RESULTS) / n:.1f}")
    c4.metric("Model", model)

    st.subheader("Accuracy by difficulty")
    cols = st.columns(3)
    for col, level in zip(cols, ["simple", "medium", "hard"]):
        rows = [r for r in RESULTS if CASES.get(r["case_id"], {}).get("difficulty") == level]
        if rows:
            ok = sum(as_bool(r["correct"]) for r in rows)
            col.metric(level.title(), f"{ok}/{len(rows)}", f"{ok / len(rows):.0%}")

    st.subheader("Every case")
    table = []
    for r in RESULTS:
        case = CASES.get(r["case_id"], {})
        table.append({
            "Case": r["case_id"],
            "Difficulty": case.get("difficulty", ""),
            "Fault": ", ".join(f"{t}: {f}" for t, f in case.get("faults", {}).items()) or "-",
            "Expected": r["expected"],
            "Agent said": r["resolution"],
            "Result": "✅" if as_bool(r["correct"]) else "❌",
            "Tool calls": int(as_num(r["tool_calls"])),
        })
    st.dataframe(table, width="stretch", hide_index=True)

    misses = [r["case_id"] for r in RESULTS if not as_bool(r["correct"])]
    if misses:
        st.info("Misses: " + ", ".join(misses) + ". Open them in **2. Case replay** to see why.")


# ---------- 2. case replay ----------
elif page == "2. Case replay":
    st.title("Case replay")
    if not RESULTS:
        st.error("results/baseline_results.json not found.")
        st.stop()

    by_id = {r["case_id"]: r for r in RESULTS}
    case_id = st.selectbox(
        "Pick a case",
        list(by_id),
        format_func=lambda cid: f"{cid}  {'✅' if as_bool(by_id[cid]['correct']) else '❌'}",
    )
    r = by_id[case_id]
    case = CASES.get(case_id, {})

    st.markdown("**Customer message**")
    st.info(case.get("customer_message", ""))
    if case.get("faults"):
        for tool, fault in case["faults"].items():
            st.warning(f"Injected fault: `{tool}` → **{fault}**")

    c1, c2, c3 = st.columns(3)
    c1.metric("Expected", r["expected"])
    c2.metric("Agent decided", r["resolution"])
    c3.metric("Result", "Correct ✅" if as_bool(r["correct"]) else "Wrong ❌")

    st.subheader("Tool calls, step by step")
    trace = as_list(r.get("trace"))
    if not trace:
        st.caption("No tool calls were saved for this case.")
    for i, step in enumerate(trace, 1):
        out = step.get("output", {})
        ok = out.get("ok", False)
        label = f"{i}. {step.get('tool', '?')}  {'✅ ok' if ok else '⚠️ ' + out.get('error', {}).get('type', 'error')}"
        with st.expander(label):
            st.markdown("Input")
            st.json(step.get("input", {}))
            st.markdown("Output")
            st.json(out)

    st.subheader("Agent's reasoning")
    st.write(r.get("reasoning", ""))
    unresolved = as_list(r.get("unresolved"))
    if unresolved:
        st.markdown("**Unresolved:** " + "; ".join(map(str, unresolved)))

    st.subheader("Why this is the right answer")
    st.write(case.get("why", ""))


# ---------- 3. tools and faults ----------
elif page == "3. Tools and faults":
    st.title("Tools and fault injection")
    st.caption("Runs the real simulated tools on the local data. No AI involved.")

    from tools import faults
    from tools.get_order import get_order
    from tools.get_shipment_status import get_shipment_status
    from tools.get_payment_record import get_payment_record
    from tools.check_inventory import check_inventory
    from tools.check_return_policy import check_return_policy

    faults.set_latency(0)

    tool = st.selectbox("Tool", [
        "get_order", "get_shipment_status", "get_payment_record",
        "check_inventory", "check_return_policy",
    ])
    fault = st.radio("Fault", ["none", "timeout", "server_error", "incomplete"], horizontal=True)

    if tool in ("get_order", "get_shipment_status", "get_payment_record"):
        order_id = st.text_input("order_id", "ORD-1001")
        call = {"get_order": get_order, "get_shipment_status": get_shipment_status,
                "get_payment_record": get_payment_record}[tool]
        run = lambda: call(order_id)
    elif tool == "check_inventory":
        sku = st.text_input("sku", "SKU-HEAD-01")
        run = lambda: check_inventory(sku)
    else:
        category = st.text_input("item_category", "electronics")
        delivered = st.checkbox("Item was delivered", value=True)
        days = st.number_input("days_since_delivery", 0, 400, 2) if delivered else None
        reason = st.selectbox("reason", ["damaged", "defective", "wrong_item",
                                         "change_of_mind", "not_received"])
        run = lambda: check_return_policy(category, days, reason)

    if st.button("Call tool", type="primary"):
        faults.clear_faults()
        if fault != "none":
            faults.set_fault(tool, fault)
        try:
            result = run()
        finally:
            faults.clear_faults()
        if result.get("ok"):
            st.success("ok: true")
        else:
            st.error(f"ok: false ({result.get('error', {}).get('type')})")
        st.json(result)
        if fault == "incomplete":
            st.caption("Incomplete looks like a success, but half the fields are missing.")


# ---------- 4. architectures ----------
else:
    st.title("Four architectures")
    st.markdown(
        "| Mode | Shape |\n|---|---|\n"
        "| Single | One agent calls all tools itself |\n"
        "| Sequential | Order → Shipping → Policy → Inventory → Payment → Reviewer → Verifier |\n"
        "| Parallel | All 5 specialists at once → Reviewer → Verifier |\n"
        "| **Hybrid** | Order first → 4 checks in parallel → Reviewer → Verifier |"
    )
    st.caption("Every decision is a recommendation: a human approves it (needs_human=True).")

    st.subheader("Benchmark results")
    if BENCH_FILE.exists():
        with open(BENCH_FILE, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        modes = sorted({r["mode"] for r in rows})
        summary = []
        for m in modes:
            mr = [r for r in rows if r["mode"] == m]
            ok = sum(as_bool(r["correct"]) for r in mr)
            summary.append({
                "Mode": m,
                "Cases": len(mr),
                "Accuracy": f"{ok / len(mr):.0%}",
                "Avg seconds": round(sum(as_num(r["seconds"]) for r in mr) / len(mr), 1),
                "Avg tool calls": round(sum(as_num(r["tool_calls"]) for r in mr) / len(mr), 1),
                "Avg AI calls": round(sum(as_num(r["llm_calls"]) for r in mr) / len(mr), 1),
            })
        st.dataframe(summary, width="stretch", hide_index=True)
        with st.expander("Every row"):
            st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.caption("eval/results.csv not found. Run: python -m eval.benchmark")
