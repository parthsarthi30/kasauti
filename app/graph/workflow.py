"""C10: LangGraph workflow for Kasauti."""

import argparse
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from app.contracts import State
from app.graph.router import next_after_router
from app.storage.db import save_run

NodeFn = Callable[[State], dict]


@dataclass
class Nodes:
    """Functions used by the workflow."""

    analyse: NodeFn
    write_tests: NodeFn
    write_code: NodeFn
    run_tests: NodeFn
    analyse_code: NodeFn
    judge: NodeFn
    report: NodeFn


def default_nodes() -> Nodes:
    """Load the actual Kasauti components."""

    from app.analysis.static import analyse
    from app.graph.nodes.analyser import analyse_spec
    from app.graph.nodes.coder import write_code
    from app.graph.nodes.judge import judge_code
    from app.graph.nodes.test_writer import write_tests
    from app.sandbox.runner import run_tests
    from app.report import build_report

    def run_tests_node(state: State) -> dict:
        result = run_tests(state["code"], state["tests"])
        return {"test_result": result}

    def analyse_code_node(state: State) -> dict:
        return {"findings": analyse(state["code"])}

    def report_node(state: State) -> dict:
        return {"report_md": build_report(state)}

    return Nodes(
        analyse=analyse_spec,
        write_tests=write_tests,
        write_code=write_code,
        run_tests=run_tests_node,
        analyse_code=analyse_code_node,
        judge=judge_code,
        report=report_node,
    )


def _blind(state: State) -> State:
    """Hide implementation details from the test writer."""

    return {
        **state,
        "code": "",
        "feedback": "",
        "test_result": None,
        "findings": [],
        "judgements": [],
        "iteration": 0,
    }


def _write_tests_blind(state: State, nodes: Nodes) -> dict:
    """Generate tests without exposing the implementation."""
    return nodes.write_tests(_blind(state))


def _after_tests(state: State) -> str:
    """Choose the next step based on the run mode."""
    return "write_code" if state["mode"] == "generate" else "run_tests"


def _after_router(state: State) -> str:
    """Choose repair or report based on the router's status."""
    return "repair" if state["status"] == "running" else "report"


def _prepare_feedback(state: State) -> dict:
    """Collect problems for the next code repair."""

    feedback = []

    result = state["test_result"]
    if result and (result["failed"] or result["errors"]):
        errors = "\n".join(error[-800:] for error in result["errors"][:3])
        feedback.append(f"Test failures: {result['failed']}\n{errors}")

    for f in state["findings"]:
        if f["tool"] == "bandit" and f["severity"] == "high":
            feedback.append(f'Security problem on line {f["line"]}: {f["message"]}')

    low_scores = [j for j in state["judgements"] if j["score"] < 0.7]
    if low_scores:
        feedback.append(
            "Requirement compliance issues:\n"
            + "\n".join(f'{j["requirement_id"]}: {j["reason"]}' for j in low_scores)
        )

    return {"feedback": "\n\n".join(feedback)}


def _update_router(state: State) -> dict:
    """Apply the router decision to the workflow state."""
    return next_after_router(state)


def build_workflow(nodes: Nodes | None = None):
    """Build and compile the Kasauti workflow."""

    nodes = nodes or default_nodes()

    builder = StateGraph(State)

    builder.add_node("analyse", nodes.analyse)
    builder.add_node(
        "write_tests",
        lambda state: _write_tests_blind(state, nodes),
    )
    builder.add_node("write_code", nodes.write_code)
    builder.add_node("run_tests", nodes.run_tests)
    builder.add_node("analyse_code", nodes.analyse_code)
    builder.add_node("judge", nodes.judge)
    builder.add_node("router", _update_router)
    builder.add_node("prepare_feedback", _prepare_feedback)
    builder.add_node("report", nodes.report)

    builder.add_edge(START, "analyse")
    builder.add_edge("analyse", "write_tests")

    builder.add_conditional_edges(
        "write_tests",
        _after_tests,
        {
            "write_code": "write_code",
            "run_tests": "run_tests",
        },
    )

    builder.add_edge("write_code", "run_tests")
    builder.add_edge("run_tests", "analyse_code")
    builder.add_edge("analyse_code", "judge")
    builder.add_edge("judge", "router")

    builder.add_conditional_edges(
        "router",
        _after_router,
        {
            "repair": "prepare_feedback",
            "report": "report",
        },
    )

    builder.add_edge("prepare_feedback", "write_code")
    builder.add_edge("report", END)

    return builder.compile()


def new_state(spec: str, code: str = "", run_id: str | None = None) -> State:
    """The state of a run before any step. Passing code means evaluate mode."""
    return {
        "run_id": run_id or uuid.uuid4().hex[:12],
        "mode": "evaluate" if code else "generate",
        "spec": spec,
        "requirements": [],
        "questions": [],
        "code": code,
        "tests": "",
        "test_result": None,
        "findings": [],
        "judgements": [],
        "feedback": "",
        "iteration": 0,
        "status": "running",
        "report_md": "",
    }


def run_workflow(
    spec: str,
    code: str = "",
    on_step=None,
    run_id: str | None = None,
    on_state=None,
) -> State:
    """Run one job. Passing code switches to evaluate mode."""
    state = new_state(spec, code, run_id)
    final = state
    for kind, chunk in build_workflow().stream(
        state, {"recursion_limit": 50}, stream_mode=["updates", "values"]
    ):
        if kind == "values":
            final = chunk
            if on_state:
                on_state(final)
        elif on_step:
            for node in chunk:
                on_step(node)
    save_run(final)
    return final


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Kasauti on a specification.")
    parser.add_argument("spec", help="text file with the specification")
    parser.add_argument("--code", help="existing Python file to evaluate")
    args = parser.parse_args()

    spec = Path(args.spec).read_text(encoding="utf-8-sig")
    code = Path(args.code).read_text(encoding="utf-8-sig") if args.code else ""
    state = run_workflow(spec, code, on_step=lambda node: print(f"done: {node}"))

    Path("test_solution.py").write_text(state["tests"], encoding="utf-8")
    Path("report.md").write_text(state["report_md"], encoding="utf-8")
    if state["mode"] == "generate":
        Path("solution.py").write_text(state["code"], encoding="utf-8")

    result = state["test_result"]
    print(f'\nRun {state["run_id"]}: {state["status"].upper()}')
    print(f'Repair rounds: {state["iteration"]}')
    print(f'Tests: {result["passed"]} passed, {result["failed"]} failed')
    for j in state["judgements"]:
        print(f'{j["requirement_id"]}: {j["score"]} {j["reason"]}')


if __name__ == "__main__":
    main()
