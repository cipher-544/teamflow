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


def call_llm(prompt, provider=None):
    provider = (provider or PROVIDER).lower()
    for _ in range(5):
        try:
            return _call_once(prompt, provider)
        except Exception as e:
            msg = str(e)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "rate_limit" in msg:
                print("Rate limit hit, waiting 45 seconds...")
                time.sleep(45)
                continue
            raise
    raise RuntimeError("Gave up after repeated rate-limit errors")