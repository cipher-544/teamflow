from agents.llm import call_llm


def run_agent(prompt, schema, retries=1):
    last = None
    for _ in range(retries + 1):
        text = call_llm(prompt)
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return schema.model_validate_json(text)
        except Exception as e:
            last = e
    raise ValueError(f"Invalid output from model: {last}")