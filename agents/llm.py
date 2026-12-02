import os
import time
from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")


def _call_once(prompt, provider):
    if provider == "groq":
        from groq import Groq
        client = Groq()
        r = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        return r.choices[0].message.content.strip()

    if provider == "gemini":
        from google import genai
        from google.genai import types
        client = genai.Client()
        r = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        return r.text.strip()

    raise ValueError(f"Unknown provider: {provider}")


def _busy(e):
    """True if the error means 'too many requests' or 'server overloaded'."""
    msg = str(e)
    return any(w in msg for w in ("429", "RESOURCE_EXHAUSTED", "rate_limit",
                                  "503", "UNAVAILABLE", "overloaded"))


def call_llm(prompt, provider=None):
    """Try the main provider. If it is rate-limited, try the other one at once.
    Only if both are busy, wait 45 seconds and go again (up to 3 rounds)."""
    first = (provider or PROVIDER).lower()
    second = "gemini" if first == "groq" else "groq"
    for _ in range(3):
        try:
            return _call_once(prompt, first)
        except Exception as e:
            if not _busy(e):
                raise
            print(f"{first} is busy, trying {second}...")
        try:
            return _call_once(prompt, second)
        except Exception as e:
            print(f"{second} failed too ({str(e)[:60]}), waiting 45 seconds...")
        time.sleep(45)
    raise RuntimeError("Both Groq and Gemini kept failing")