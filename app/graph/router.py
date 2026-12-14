from app.contracts import State

MAX_REPAIR_ROUNDS = 3


def route(state: State) -> str:
    """Decide whether to accept, repair or stop the run."""

    tests = state["test_result"]
    findings = state["findings"]
    judgements = state["judgements"]

    tests_passed = (
        tests is not None
        and tests["failed"] == 0
        and not tests["errors"]
        and not tests["timed_out"]
    )

    no_high_bandit = not any(
        f["tool"] == "bandit" and f["severity"] == "high" for f in findings
    )

    requirements_passed = len(judgements) == len(state["requirements"]) and all(
        j["score"] >= 0.7 for j in judgements
    )

    if tests_passed and no_high_bandit and requirements_passed:
        return "accept"

    if state["mode"] == "evaluate":
        return "stop"

    if state["iteration"] < MAX_REPAIR_ROUNDS:
        return "repair"

    return "stop"


def next_after_router(state: State) -> dict:
    """Update the final status after the router decision."""

    decision = route(state)

    if decision == "accept":
        return {"status": "accepted"}

    if decision == "repair":
        return {
            "iteration": state["iteration"] + 1,
            "status": "running",
        }

    return {"status": "unresolved"}
