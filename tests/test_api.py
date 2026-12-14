"""Checks the API with stand-ins for the slow parts. No LLM and no Docker."""

import time

import pytest
from fastapi.testclient import TestClient

from app.api import main
from app.graph import workflow
from app.llm import provider


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("KASAUTI_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("GROQ_API_KEY", "server-key")
    return TestClient(main.app, base_url="http://localhost")


def fake_nodes(keys):
    def analyse(state):
        keys.append(provider.select_provider()[2])
        return {"requirements": [{"id": "R1", "text": "x"}], "questions": []}

    result = {
        "passed": 1,
        "failed": 0,
        "errors": [],
        "line_coverage": 100.0,
        "branch_coverage": 100.0,
        "timed_out": False,
    }
    judged = [{"requirement_id": "R1", "score": 0.9, "reason": "ok"}]
    return workflow.Nodes(
        analyse=analyse,
        write_tests=lambda s: {"tests": "t"},
        write_code=lambda s: {"code": "x = 1"},
        run_tests=lambda s: {"test_result": result},
        analyse_code=lambda s: {"findings": []},
        judge=lambda s: {"judgements": judged},
        report=lambda s: {"report_md": "report"},
    )


def wait(client, run_id):
    for _ in range(100):
        run = client.get(f"/api/runs/{run_id}").json()
        if run["status"] != "running":
            return run
        time.sleep(0.05)
    raise AssertionError("The run did not finish.")


def test_run_uses_the_user_key_and_never_stores_it(client, monkeypatch, tmp_path):
    keys = []
    monkeypatch.setattr(workflow, "default_nodes", lambda: fake_nodes(keys))
    body = {"mode": "generate", "spec": "s", "apiKey": "user-secret"}
    run = wait(client, client.post("/api/runs", json=body).json()["run_id"])

    assert run["status"] == "accepted"
    assert run["report_md"] == "report"
    assert keys == ["user-secret"]
    assert b"user-secret" not in (tmp_path / "test.db").read_bytes()
    assert client.get("/api/runs").json()[0]["status"] == "accepted"


def test_failure_is_reported_without_the_key(client, monkeypatch):
    def broken():
        raise RuntimeError("bad key user-secret")

    monkeypatch.setattr(workflow, "default_nodes", broken)
    body = {"mode": "generate", "spec": "s", "apiKey": "user-secret"}
    run = wait(client, client.post("/api/runs", json=body).json()["run_id"])

    assert run["status"] == "unresolved"
    assert run["error"] == "RuntimeError: bad key ***"


def test_rejects_bad_requests(client):
    empty = {"mode": "evaluate", "spec": "s", "code": ""}
    assert client.post("/api/runs", json=empty).status_code == 400
    assert client.get("/api/runs/unknown").status_code == 404
