from app.sandbox.runner import run_tests

TESTS = """from solution import add

def test_r1_add():
    assert add(2, 3) == 5
"""

cases = {
    "correct code": "def add(a, b):\n    return a + b\n",
    "wrong code": "def add(a, b):\n    return a - b\n",
    "infinite loop": "def add(a, b):\n    while True:\n        pass\n",
}

for label, code in cases.items():
    result = run_tests(code, TESTS, timeout=30)
    print(
        f"{label}: passed={result['passed']} failed={result['failed']} "
        f"coverage={result['line_coverage']} timed_out={result['timed_out']}"
    )
