import os

from agents.single_agent import run_single_agent, MODEL as GEMINI_MODEL
from agents.groq_agent import run_groq_agent, GROQ_MODEL


def run_agent(case: dict) -> dict:
    """LLM_PROVIDER = gemini | groq | auto (default: gemini, then groq on failure)."""
    provider = os.environ.get("LLM_PROVIDER", "auto").lower()

    if provider == "groq":
        r = run_groq_agent(case)
        r.update(provider="groq", model=GROQ_MODEL, fallback_used=False)
        return r

    r = run_single_agent(case)
    r.update(provider="gemini", model=GEMINI_MODEL, fallback_used=False)

    # Fall back only on an API-level failure, not on a wrong answer
    if provider == "auto" and r["error"]:
        gemini_error = r["error"]
        r = run_groq_agent(case)
        r.update(provider="groq", model=GROQ_MODEL, fallback_used=True,
                 gemini_error=gemini_error[:300])
    return r