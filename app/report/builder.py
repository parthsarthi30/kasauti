"""C11: build a readable Markdown report from the workflow state."""

from app.contracts import State
from app.report.documentation import document_code

PASS_SCORE = 0.7


def _cell(text: str) -> str:
    """Make text safe for a Markdown table cell."""
    return " ".join(str(text).split()).replace("|", "\\|")


def _table(headers: list[str], rows: list[list]) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + " --- |" * len(headers),
    ]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return lines


def _problems(state: State) -> list[str]:
    """The reasons why a run was not accepted."""
    problems = []
    result = state["test_result"]
    if result is None:
        problems.append("The tests were not run.")
    elif result["timed_out"]:
        problems.append("The tests did not finish in time.")
    elif result["failed"] or result["passed"] == 0:
        problems.append(f'{result["failed"]} test(s) failed.')

    for f in state["findings"]:
        if f["tool"] == "bandit" and f["severity"] == "high":
            problems.append(f'High severity security issue on line {f["line"]}.')

    scores = {j["requirement_id"]: j["score"] for j in state["judgements"]}
    for r in state["requirements"]:
        if scores.get(r["id"], 0) < PASS_SCORE:
            problems.append(f'Requirement {r["id"]} is not satisfied.')
    return problems


def _requirements_section(state: State) -> list[str]:
    judged = {j["requirement_id"]: j for j in state["judgements"]}
    rows = []
    for r in state["requirements"]:
        j = judged.get(r["id"])
        if j is None:
            rows.append([r["id"], r["text"], "-", "Not judged", "-"])
        else:
            verdict = "Met" if j["score"] >= PASS_SCORE else "Not met"
            rows.append([r["id"], r["text"], j["score"], verdict, j["reason"]])
    headers = ["ID", "Requirement", "Score", "Verdict", "Reason"]
    return ["## Requirements", ""] + _table(headers, rows)


def _tests_section(state: State) -> list[str]:
    result = state["test_result"]
    if result is None:
        return ["## Tests", "", "The tests were not run."]
    lines = ["## Tests", ""]
    lines += _table(
        ["Passed", "Failed", "Line coverage", "Branch coverage"],
        [
            [
                result["passed"],
                result["failed"],
                f'{result["line_coverage"]}%',
                f'{result["branch_coverage"]}%',
            ]
        ],
    )
    for error in result["errors"][:5]:
        lines += ["", "~~~text", error[-1000:], "~~~"]
    if len(result["errors"]) > 5:
        lines += ["", f'{len(result["errors"]) - 5} more errors are not shown.']
    return lines


def _findings_section(state: State) -> list[str]:
    lines = ["## Static analysis", ""]
    if not state["findings"]:
        return lines + ["No issues found."]
    rows = [
        [f["tool"], f["severity"], f["line"], f["code"], f["message"]]
        for f in state["findings"]
    ]
    return lines + _table(["Tool", "Severity", "Line", "Code", "Message"], rows)


def build_report(state: State) -> str:
    accepted = state["status"] == "accepted"
    mode = "Code generation" if state["mode"] == "generate" else "Code evaluation"

    lines = [
        f'# Kasauti report: {state["run_id"]}',
        "",
        f'**Result:** {"Accepted" if accepted else "Not accepted"}  ',
        f"**Mode:** {mode}  ",
        f'**Repair rounds:** {state["iteration"]}',
        "",
        "## Specification",
        "",
        "~~~text",
        state["spec"].strip(),
        "~~~",
    ]
    if not accepted:
        lines += ["", "## Why it was not accepted", ""]
        lines += [f"- {p}" for p in _problems(state)]

    lines += [""] + _requirements_section(state)
    lines += [""] + _tests_section(state)
    lines += [""] + _findings_section(state)

    if state["questions"]:
        lines += ["", "## Unclear points in the specification", ""]
        lines += [f"- {q}" for q in state["questions"]]

    if state["mode"] == "evaluate":
        lines += ["", "## Documentation", "", document_code(state["code"])]

    return "\n".join(lines) + "\n"
