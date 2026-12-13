from app.contracts import State
from app.graph.nodes.common import extract_code
from app.llm.provider import generate

SYSTEM = """You are a strict software tester.
Write pytest tests from the requirements alone. You cannot see the implementation.
Rules:
- Import what you test from the module "solution".
- Put the requirement id in every test name, for example test_r2_basic_case.
- Cover normal cases, boundary cases and invalid input that the requirements mention.
- Use Hypothesis for properties that must hold for every input.
- Never test behaviour that the requirements do not state.
- Work out each expected value carefully.
Reply with a single Python code block and nothing else."""


def write_tests(state: State) -> dict:
    lines = [f'{r["id"]}: {r["text"]}' for r in state["requirements"]]
    prompt = "Requirements:\n" + "\n".join(lines)

    for attempt in range(2):
        reply = generate(SYSTEM, prompt)
        try:
            tests = extract_code(reply)
            if "solution" not in tests:
                raise ValueError("The tests do not import from solution.")
            return {"tests": tests}
        except (ValueError, SyntaxError):
            if attempt == 1:
                raise
