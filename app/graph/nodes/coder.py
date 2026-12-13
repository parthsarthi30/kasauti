from app.contracts import State
from app.graph.nodes.common import extract_code
from app.llm.provider import generate

SYSTEM = """You are a careful Python developer.
Write one module that satisfies every requirement.
Reply with a single Python code block and nothing else.
Do not write tests, example calls or input() prompts."""


def write_code(state: State) -> dict:
    lines = [f'{r["id"]}: {r["text"]}' for r in state["requirements"]]
    prompt = "Requirements:\n" + "\n".join(lines)
    if state.get("feedback"):
        prompt += (
            f'\n\nYour previous code:\n{state["code"]}'
            f'\nProblems to fix:\n{state["feedback"]}'
            "\nChange only what these problems require."
        )

    for attempt in range(2):
        reply = generate(SYSTEM, prompt)
        try:
            return {"code": extract_code(reply)}
        except (ValueError, SyntaxError):
            if attempt == 1:
                raise
