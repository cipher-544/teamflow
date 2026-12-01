# Test with:  python -m llm
# Gemini first; if it fails or hits a rate limit, Groq takes over.
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

load_dotenv()

primary = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
    temperature=0, timeout=30, max_retries=1)
backup = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    temperature=0, timeout=30, max_retries=1)

llm = primary.with_fallbacks([backup])


def structured(schema):
    """LLM that returns a Pydantic object (e.g. Recommendation)."""
    return primary.with_structured_output(schema).with_fallbacks(
        [backup.with_structured_output(schema)])


if __name__ == "__main__":
    for name, model in [("Gemini", primary), ("Groq", backup), ("Combo", llm)]:
        try:
            print(f"{name:7}:", model.invoke("Say OK in one word").content)
        except Exception as e:
            print(f"{name:7}: FAILED ->", str(e)[:80])
