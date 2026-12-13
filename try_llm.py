from app.llm.provider import LLMError, generate, select_provider

try:
    name, model, _ = select_provider()
    print("Using:", name, model)
    print(
        generate(
            "You are a Python expert. Reply with code only.",
            "Write a function add(a, b) that returns the sum.",
        )
    )
except LLMError as error:
    print("ERROR:", error)
