import pytest

from app.contracts import State
from app.storage import db


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("KASAUTI_DB", str(tmp_path / "test.db"))


def make_state(run_id="r1", **over) -> State:
    s: State = {
        "run_id": run_id,
        "mode": "generate",
        "spec": "Second largest distinct value in a list",
        "requirements": [{"id": "R1", "text": "Return second largest distinct"}],
        "questions": ["What should an empty list return?"],
        "code": "def f(x):\n    return None\n",
        "tests": "def test_r1_empty():\n    pass\n",
        "test_result": {
            "passed": 3, "failed": 1, "errors": ["test_r1 ..."],
            "line_coverage": 91.5, "branch_coverage": 80.0, "timed_out": False,
        },
        "findings": [
            {"tool": "bandit", "severity": "high", "line": 2, "code": "B307", "message": "eval"}
        ],
        "judgements": [{"requirement_id": "R1", "score": 0.8, "reason": "ok"}],
        "feedback": "",
        "iteration": 1,
        "status": "running",
        "report_md": "# Report",
    }
    s.update(over)
    return s


def test_save_then_load_returns_same_state():
    s = make_state()
    db.save_run(s)
    assert db.load_run("r1") == s


def test_none_test_result_and_unicode_roundtrip():
    s = make_state(test_result=None, spec="सूची में दूसरा सबसे बड़ा")
    db.save_run(s)
    assert db.load_run("r1") == s


def test_save_same_run_id_updates_and_keeps_created_at():
    db.save_run(make_state(status="running"))
    created = db.list_runs()[0]["created_at"]
    db.save_run(make_state(status="accepted", iteration=2))
    runs = db.list_runs()
    assert len(runs) == 1
    assert runs[0]["status"] == "accepted"
    assert runs[0]["created_at"] == created
    assert db.load_run("r1")["iteration"] == 2


def test_load_missing_raises_keyerror():
    with pytest.raises(KeyError):
        db.load_run("nope")


def test_list_runs_newest_first_and_summary_fields():
    db.save_run(make_state("a"))
    db.save_run(make_state("b", mode="evaluate", spec="x" * 200))
    runs = db.list_runs()
    assert [r["run_id"] for r in runs] == ["b", "a"]
    assert set(runs[0]) == {"run_id", "created_at", "mode", "status", "spec_preview"}
    assert runs[0]["mode"] == "evaluate"
    assert len(runs[0]["spec_preview"]) == db.SPEC_PREVIEW_CHARS


def test_list_runs_empty():
    assert db.list_runs() == []
