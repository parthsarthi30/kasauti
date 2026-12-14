import pytest

from app.report import build_report, builder


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    monkeypatch.setattr(builder, "document_code", lambda code: "DOCS")


def make_state(**changes):
    state = {
        "run_id": "abc",
        "mode": "generate",
        "spec": "Add two numbers.",
        "requirements": [{"id": "R1", "text": "Return a | b."}],
        "questions": [],
        "code": "x = 1\n",
        "tests": "",
        "test_result": {
            "passed": 2,
            "failed": 0,
            "errors": [],
            "line_coverage": 100.0,
            "branch_coverage": 100.0,
            "timed_out": False,
        },
        "findings": [],
        "judgements": [{"requirement_id": "R1", "score": 0.9, "reason": "ok\nfine"}],
        "feedback": "",
        "iteration": 0,
        "status": "accepted",
        "report_md": "",
    }
    return {**state, **changes}


def test_accepted_report():
    report = build_report(make_state())
    assert "**Result:** Accepted" in report
    assert "| R1 | Return a \\| b. | 0.9 | Met | ok fine |" in report
    assert "No issues found." in report
    assert "Documentation" not in report


def test_unaccepted_evaluation_explains_why_and_documents():
    report = build_report(
        make_state(mode="evaluate", status="unresolved", judgements=[])
    )
    assert "Requirement R1 is not satisfied." in report
    assert "Not judged" in report
    assert "DOCS" in report


def test_missing_test_result():
    report = build_report(make_state(test_result=None, status="unresolved"))
    assert "The tests were not run." in report
