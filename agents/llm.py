import os
import time
from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# Switch to the other provider when one is busy? Off by default, so a benchmark
# run uses ONE model only. Put LLM_FALLBACK=on in .env to turn it on.
FALLBACK = os.getenv("LLM_FALLBACK", "off").lower() == "on"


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
                                  "503", "UNAVAILABLE", "overloaded"))


def call_llm(prompt, provider=None):
    """Try the main provider. If it is busy:
    - fallback OFF (default): wait 45 seconds and try the same one again.
    - fallback ON: try the other provider at once, then wait if both are busy.
    Up to 3 rounds."""
    first = (provider or PROVIDER).lower()
    second = "gemini" if first == "groq" else "groq"
    for _ in range(3):
        try:
            return _call_once(prompt, first)
        except Exception as e:
            if not _busy(e):
                raise
            print(f"{first} is busy...")
        if FALLBACK:
            try:
                return _call_once(prompt, second)
            except Exception as e:
                print(f"{second} failed too ({str(e)[:60]})")
        print("Waiting 45 seconds...")
        time.sleep(45)
    raise RuntimeError("The AI kept failing after 3 tries")