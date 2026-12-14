from app.graph.router import next_after_router, route


def make_state():
    return {
        "run_id": "test-123",
        "mode": "generate",
        "spec": "Test specification",
        "requirements": [{"id": "R1", "text": "Return sum of two numbers"}],
        "questions": [],
        "code": "def add(a, b): return a + b",
        "tests": "def test_add(): pass",
        "test_result": {
            "passed": 1,
            "failed": 0,
            "errors": [],
            "line_coverage": 100.0,
            "branch_coverage": 100.0,
            "timed_out": False,
        },
        "findings": [],
        "judgements": [{"requirement_id": "R1", "score": 0.95, "reason": "Correct"}],
        "feedback": "",
        "iteration": 0,
        "status": "running",
        "report_md": "",
    }


def test_accept_when_all_checks_pass():
    state = make_state()
    assert route(state) == "accept"


def test_repair_when_tests_fail():
    state = make_state()
    state["test_result"]["failed"] = 1
    assert route(state) == "repair"


def test_repair_when_high_bandit_finding_exists():
    state = make_state()
    state["findings"] = [
        {
            "tool": "bandit",
            "severity": "high",
            "line": 5,
            "code": "B307",
            "message": "Use of eval",
        }
    ]
    assert route(state) == "repair"


def test_repair_when_judge_score_is_low():
    state = make_state()
    state["judgements"][0]["score"] = 0.5
    assert route(state) == "repair"


def test_stop_after_max_repair_rounds():
    state = make_state()
    state["test_result"]["failed"] = 1
    state["iteration"] = 3
    assert route(state) == "stop"


def test_evaluate_mode_does_not_repair():
    state = make_state()
    state["mode"] = "evaluate"
    state["test_result"]["failed"] = 1
    assert route(state) == "stop"


def test_next_after_router_increments_iteration():
    state = make_state()
    state["test_result"]["failed"] = 1

    update = next_after_router(state)

    assert update["iteration"] == 1
    assert update["status"] == "running"
