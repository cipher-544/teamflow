import json
import os
import time

from groq import Groq

# Reuse the prompt, tools and declarations from the Gemini agent
from agents.single_agent import SYSTEM_PROMPT, TOOL_FUNCTIONS, DECLARATIONS

GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")


def _lower_types(schema):
    """Gemini writes types like "OBJECT"/"STRING"; Groq wants "object"/"string"."""
    if isinstance(schema, dict):
        return {k: (v.lower() if k == "type" and isinstance(v, str) else _lower_types(v))
                for k, v in schema.items()}
    if isinstance(schema, list):
        return [_lower_types(x) for x in schema]
    return schema


def _params(d):
    """Get the parameter schema from a Gemini declaration, whichever way it was written."""
    schema = getattr(d, "parameters_json_schema", None)
    if schema is None and getattr(d, "parameters", None) is not None:
        p = d.parameters
        schema = p.model_dump(exclude_none=True) if hasattr(p, "model_dump") else p
    return _lower_types(schema or {"type": "object", "properties": {}})


# Groq uses the OpenAI-style tool format, so convert the Gemini declarations
GROQ_TOOLS = [
    {"type": "function",
     "function": {"name": d.name,
                  "description": d.description or "",
                  "parameters": _params(d)}}
    for d in DECLARATIONS
]


def _create_with_retry(client, messages, tries=3):
    for attempt in range(tries):
        try:
            return client.chat.completions.create(
                model=GROQ_MODEL, messages=messages, tools=GROQ_TOOLS,
                tool_choice="auto", temperature=0, max_tokens=1000)
        except Exception as exc:
            text = str(exc)
            if attempt < tries - 1 and ("429" in text or "503" in text):
                time.sleep(15 * (attempt + 1))
                continue
            raise
    raise RuntimeError("Groq request failed after retries")


def run_groq_agent(case: dict, max_steps: int = 10) -> dict:
    client = Groq()  # reads GROQ_API_KEY from the environment

    # cases.json calls it "complaint"; older code called it "customer_message"
    customer_message = case.get("customer_message") or case.get("complaint", "")
    order_id = case.get("order_id") or "not provided"

    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": (f"Order ID: {order_id}\n"
                                     f"Customer message: {customer_message}")},
    ]

    trace, tool_calls, tokens_in, tokens_out = [], 0, 0, 0
    final, error = None, None
    start = time.perf_counter()

    try:
        for step in range(max_steps):
            # FIX: use Groq's model WITH the tools (and the retry helper)
            response = _create_with_retry(client, messages)

            if response.usage:
                tokens_in += response.usage.prompt_tokens or 0
                tokens_out += response.usage.completion_tokens or 0

            msg = response.choices[0].message
            if not msg.tool_calls:  # answered in plain text without submitting
                break

            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {"id": tc.id,
                     "type": "function",
                     "function": {"name": tc.function.name,
                                  "arguments": tc.function.arguments}}
                    for tc in msg.tool_calls
                ],
            })

            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}

                if tc.function.name == "submit_resolution":
                    final = args
                    trace.append({"step": step, "tool": tc.function.name, "input": args})
                    # every tool call needs an answer, or the next request fails
                    messages.append({"role": "tool", "tool_call_id": tc.id,
                                     "content": json.dumps({"ok": True})})
                    continue

                tool_calls += 1
                fn = TOOL_FUNCTIONS.get(tc.function.name)
                if fn is None:
                    result = {"ok": False, "error": {"type": "unknown_tool",
                                                     "message": tc.function.name}}
                else:
                    try:
                        result = fn(**args)
                    except Exception as exc:
                        result = {"ok": False, "error": {"type": "exception",
                                                         "message": str(exc)}}
                trace.append({"step": step, "tool": tc.function.name,
                              "input": args, "output": result})
                messages.append({"role": "tool", "tool_call_id": tc.id,
                                 "content": json.dumps(result)})

            if final is not None:
                break
    except Exception as exc:
        error = str(exc)

    final = final or {}
    return {
        "case_id": case.get("case_id"),
        "architecture": "single_agent",
        "resolution": final.get("resolution", "no_decision"),
        "reasoning": final.get("reasoning", ""),
        "unresolved": list(final.get("unresolved", []) or []),
        "confidence": final.get("confidence", 0.0),
        "tool_calls": tool_calls,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "latency_s": round(time.perf_counter() - start, 2),
        "error": error,
        "trace": trace,
    }