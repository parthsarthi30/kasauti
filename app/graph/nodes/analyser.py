from app.contracts import State
from app.graph.nodes.common import extract_json
from app.llm.provider import generate

SYSTEM = """You turn a software specification into testable requirements.
Reply with JSON only, in this shape:
{"requirements": ["..."], "questions": ["..."]}
Rules:
- The first requirement states the exact function or class signature.
- Each requirement describes one checkable behaviour.
- Do not invent behaviour that the specification does not state.
- Put unclear or missing points in "questions". Use [] if there are none."""


def analyse_spec(state: State) -> dict:
    for attempt in range(2):
        reply = generate(SYSTEM, state["spec"])
        try:
            data = extract_json(reply)
            texts = [str(text).strip() for text in data["requirements"]]
            if not texts:
                raise ValueError("No requirements were returned.")
            break
        except (ValueError, KeyError, TypeError):
            if attempt == 1:
                raise

    requirements = [{"id": f"R{i}", "text": text} for i, text in enumerate(texts, 1)]
    return {"requirements": requirements, "questions": data.get("questions", [])}
