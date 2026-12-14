from app.graph.workflow import Nodes, build_workflow


def make_state(mode="generate", code=""):
    return {
        "run_id": "workflow-test",
        "mode": mode,
        "spec": "Create a function that adds two numbers.",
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


def make_nodes(calls):
    def analyse(state):
        calls.append("analyse")
        return {"requirements": [{"id": "R1", "text": "Add two numbers"}]}

    def write_tests(state):
        calls.append("write_tests")
        assert state["code"] == ""
        return {"tests": "def test_add(): pass"}

    def write_code(state):
        calls.append("write_code")
        return {"code": "def add(a, b): return a + b"}

    def run_tests(state):
        calls.append("run_tests")
        return {
            "test_result": {
                "passed": 1,
                "failed": 0,
                "errors": [],
                "line_coverage": 100.0,
                "branch_coverage": 100.0,
                "timed_out": False,
            }
        }

    def analyse_code(state):
        calls.append("analyse_code")
        return {"findings": []}

    def judge(state):
        calls.append("judge")
        return {
            "judgements": [
                {
                    "requirement_id": "R1",
                    "score": 0.95,
                    "reason": "Correct",
                }
            ]
        }

    def report(state):
        calls.append("report")
        return {"report_md": "Test report"}

    return Nodes(
        analyse=analyse,
        write_tests=write_tests,
        write_code=write_code,
        run_tests=run_tests,
        analyse_code=analyse_code,
        judge=judge,
        report=report,
    )


def test_generate_workflow_completes_successfully():
    calls = []
    graph = build_workflow(make_nodes(calls))

    result = graph.invoke(make_state())

    assert result["status"] == "accepted"
    assert result["code"] == "def add(a, b): return a + b"
    assert result["report_md"] == "Test report"

    assert calls == [
        "analyse",
        "write_tests",
        "write_code",
        "run_tests",
        "analyse_code",
        "judge",
        "report",
    ]


def test_evaluate_workflow_skips_code_generation():
    calls = []
    graph = build_workflow(make_nodes(calls))

    result = graph.invoke(
        make_state(
            mode="evaluate",
            code="def add(a, b): return a + b",
        )
    )

    assert result["status"] == "accepted"
    assert "write_code" not in calls
    assert calls == [
        "analyse",
        "write_tests",
        "run_tests",
        "analyse_code",
        "judge",
        "report",
    ]


def test_generate_workflow_repairs_failed_code():
    calls = []
    nodes = make_nodes(calls)

    attempts = 0
    original_write_code = nodes.write_code

    def run_tests(state):
        nonlocal attempts
        attempts += 1
        calls.append("run_tests")

        if attempts == 1:
            return {
                "test_result": {
                    "passed": 0,
                    "failed": 1,
                    "errors": ["AssertionError: wrong result"],
                    "line_coverage": 50.0,
                    "branch_coverage": 50.0,
                    "timed_out": False,
                }
            }

        return {
            "test_result": {
                "passed": 1,
                "failed": 0,
                "errors": [],
                "line_coverage": 100.0,
                "branch_coverage": 100.0,
                "timed_out": False,
            }
        }

    def write_code(state):
        if state["iteration"] == 1:
            assert "Test failures" in state["feedback"]

        return original_write_code(state)

    nodes.run_tests = run_tests
    nodes.write_code = write_code

    graph = build_workflow(nodes)
    result = graph.invoke(make_state())

    assert result["status"] == "accepted"
    assert result["iteration"] == 1
    assert attempts == 2
    assert calls.count("write_code") == 2


def test_generate_workflow_stops_after_max_repairs():
    calls = []
    nodes = make_nodes(calls)

    attempts = 0

    def run_tests(state):
        nonlocal attempts
        attempts += 1

        return {
            "test_result": {
                "passed": 0,
                "failed": 1,
                "errors": ["AssertionError: wrong result"],
                "line_coverage": 50.0,
                "branch_coverage": 50.0,
                "timed_out": False,
            }
        }

    nodes.run_tests = run_tests

    graph = build_workflow(nodes)
    result = graph.invoke(make_state())

    assert result["status"] == "unresolved"
    assert result["iteration"] == 3
    assert attempts == 4
    assert calls.count("write_code") == 4


def test_evaluate_workflow_stops_on_failure():
    calls = []
    nodes = make_nodes(calls)

    def run_tests(state):
        return {
            "test_result": {
                "passed": 0,
                "failed": 1,
                "errors": ["AssertionError: wrong result"],
                "line_coverage": 50.0,
                "branch_coverage": 50.0,
                "timed_out": False,
            }
        }

    nodes.run_tests = run_tests

    graph = build_workflow(nodes)
    result = graph.invoke(
        make_state(
            mode="evaluate",
            code="def add(a, b): return a - b",
        )
    )

    assert result["status"] == "unresolved"
    assert result["iteration"] == 0
    assert "write_code" not in calls
    assert result["code"] == "def add(a, b): return a - b"
