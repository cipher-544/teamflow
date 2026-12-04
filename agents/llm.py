import os
import threading
import time
from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# Switch to the other provider when one is busy? Off by default, so a benchmark
# run uses ONE model only. Put LLM_FALLBACK=on in .env to turn it on.
FALLBACK = os.getenv("LLM_FALLBACK", "off").lower() == "on"

# Free AI plans allow only a few requests at once. In parallel/hybrid mode five
# agents ask together, so we let at most LLM_MAX_PARALLEL calls run at a time
# (the graph is still parallel, the AI calls just queue up).
_SLOTS = threading.Semaphore(int(os.getenv("LLM_MAX_PARALLEL", "2")))
ROUNDS = int(os.getenv("LLM_ROUNDS", "5"))
WAIT_S = int(os.getenv("LLM_WAIT_S", "30"))


def _call_once(prompt, provider):
    if provider == "groq":
        from groq import Groq
        client = Groq()
        r = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0,
        )
        return r.choices[0].message.content.strip()

    if provider == "gemini":
        from google import genai
        from google.genai import types
        client = genai.Client()
        r = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0),
        )
        return r.text.strip()

    raise ValueError(f"Unknown provider: {provider}")


def _busy(e):
    """True if the error means 'too many requests' or 'server overloaded'."""
    msg = str(e)
    return any(w in msg for w in ("429", "RESOURCE_EXHAUSTED", "rate_limit",
                                  "503", "UNAVAILABLE", "overloaded",
                                  "Connection error", "timed out", "Timeout", "500", "502"))


def call_llm(prompt, provider=None):
    """Try the main provider. If it is busy:
    - fallback OFF (default): wait LLM_WAIT_S seconds and try the same one again.
    - fallback ON: try the other provider at once, then wait if both are busy.
    Up to LLM_ROUNDS rounds (default 5)."""
    first = (provider or PROVIDER).lower()
    second = "gemini" if first == "groq" else "groq"
    for _ in range(ROUNDS):
        try:
            with _SLOTS:
                return _call_once(prompt, first)
        except Exception as e:
            if not _busy(e):
                raise
            print(f"{first} is busy: {str(e)[:300]}")
        if FALLBACK:
            try:
                return _call_once(prompt, second)
            except Exception as e:
                print(f"{second} failed too ({str(e)[:60]})")
        print(f"Waiting {WAIT_S} seconds...")
        time.sleep(WAIT_S)
    raise RuntimeError(f"The AI kept failing after {ROUNDS} tries")