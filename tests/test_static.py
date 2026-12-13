from app.analysis.static import analyse

CLEAN = '''
def add(a: int, b: int) -> int:
    return a + b
'''

EVIL = '''
def run():
    return eval(input())
'''

TYPE_BUG = '''
def f(x: int) -> str:
    return x
'''

UNUSED = '''
import os

def f():
    return 1
'''


def _complex_code(branches: int) -> str:
    lines = ["def f(x: int) -> int:"]
    for i in range(branches):
        lines.append(f"    if x == {i}:")
        lines.append(f"        return {i}")
    lines.append("    return -1")
    return "\n".join(lines) + "\n"


def test_clean_code_has_no_findings():
    assert analyse(CLEAN) == []


def test_eval_gives_bandit_finding():
    f = [x for x in analyse(EVIL) if x["tool"] == "bandit"]
    assert f, "Bandit finding aani chahiye"
    assert f[0]["code"] == "B307"
    assert f[0]["severity"] in ("low", "medium", "high")
    assert f[0]["line"] == 3


def test_mypy_type_error():
    f = [x for x in analyse(TYPE_BUG) if x["tool"] == "mypy"]
    assert len(f) == 1
    assert f[0]["line"] == 3
    assert f[0]["code"] == "return-value"


def test_ruff_unused_import():
    f = [x for x in analyse(UNUSED) if x["tool"] == "ruff"]
    assert [x["code"] for x in f] == ["F401"]
    assert f[0]["severity"] == "medium"


def test_radon_only_above_limit():
    assert not [x for x in analyse(_complex_code(5)) if x["tool"] == "radon"]
    f = [x for x in analyse(_complex_code(12)) if x["tool"] == "radon"]
    assert len(f) == 1 and f[0]["code"] == "CC13"


def test_syntax_error_returns_single_finding():
    f = analyse("def broken(:\n    pass\n")
    assert len(f) == 1 and f[0]["code"] == "E999" and f[0]["severity"] == "high"


def test_finding_shape_matches_contract():
    for f in analyse(EVIL + UNUSED):
        assert set(f) == {"tool", "severity", "line", "code", "message"}
        assert f["tool"] in ("ruff", "mypy", "radon", "bandit")
        assert f["severity"] in ("low", "medium", "high")
        assert isinstance(f["line"], int)
