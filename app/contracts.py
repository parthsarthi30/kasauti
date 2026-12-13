from typing import Literal, Optional, TypedDict


class Requirement(TypedDict):
    id: str
    text: str


class TestResult(TypedDict):
    passed: int
    failed: int
    errors: list[str]
    line_coverage: float
    branch_coverage: float
    timed_out: bool


class Finding(TypedDict):
    tool: Literal["ruff", "mypy", "radon", "bandit"]
    severity: Literal["low", "medium", "high"]
    line: int
    code: str
    message: str


class Judgement(TypedDict):
    requirement_id: str
    score: float
    reason: str


class State(TypedDict):
    run_id: str
    mode: Literal["generate", "evaluate"]
    spec: str
    requirements: list[Requirement]
    questions: list[str]
    code: str
    tests: str
    test_result: Optional[TestResult]
    findings: list[Finding]
    judgements: list[Judgement]
    feedback: str
    iteration: int
    status: Literal["running", "accepted", "unresolved"]
    report_md: str
