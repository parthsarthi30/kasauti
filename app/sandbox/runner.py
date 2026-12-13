import json
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from app.contracts import TestResult

IMAGE = "kasauti-runner"


class SandboxError(Exception):
    """Docker itself could not run the tests."""


def _docker_command(name: str, src: Path, out: Path) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "--name",
        name,
        "--network",
        "none",
        "--memory",
        "512m",
        "--cpus",
        "1",
        "--pids-limit",
        "128",
        "--user",
        "1000",
        "-v",
        f"{src}:/work/src:ro",
        "-v",
        f"{out}:/work/out",
        "-w",
        "/tmp",
        "-e",
        "HOME=/tmp",
        "-e",
        "PYTHONPATH=/work/src",
        "-e",
        "PYTHONDONTWRITEBYTECODE=1",
        "-e",
        "COVERAGE_FILE=/tmp/.coverage",
        IMAGE,
        "pytest",
        "/work/src/test_solution.py",
        "-q",
        "-p",
        "no:cacheprovider",
        "--cov=solution",
        "--cov-branch",
        "--cov-report=json:/work/out/coverage.json",
        "--junitxml=/work/out/results.xml",
    ]


def _empty_result(error: str, timed_out: bool = False) -> TestResult:
    return {
        "passed": 0,
        "failed": 0,
        "errors": [error],
        "line_coverage": 0.0,
        "branch_coverage": 0.0,
        "timed_out": timed_out,
    }


def _read_results(out: Path, output: str) -> TestResult:
    report = out / "results.xml"
    if not report.exists():
        return _empty_result("Tests did not finish:\n" + output[-2000:])

    passed, failed, errors = 0, 0, []
    for case in ET.parse(report).getroot().iter("testcase"):
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        if problem is not None:
            failed += 1
            detail = (problem.text or problem.get("message", ""))[-1500:]
            errors.append(f'{case.get("name")}\n{detail}')
        elif case.find("skipped") is None:
            passed += 1
    if passed == 0 and failed == 0:
        errors.append("No tests ran:\n" + output[-2000:])

    line, branch = 0.0, 0.0
    coverage_file = out / "coverage.json"
    if coverage_file.exists():
        totals = json.loads(coverage_file.read_text(encoding="utf-8"))["totals"]
        if totals["num_statements"]:
            line = 100 * totals["covered_lines"] / totals["num_statements"]
            branches = totals.get("num_branches", 0)
            branch = (
                100 * totals.get("covered_branches", 0) / branches
                if branches
                else 100.0
            )

    return {
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "line_coverage": round(line, 1),
        "branch_coverage": round(branch, 1),
        "timed_out": False,
    }


def run_tests(code: str, tests: str, timeout: int = 60) -> TestResult:
    name = f"kasauti-{uuid.uuid4().hex[:8]}"
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        src, out = root / "src", root / "out"
        src.mkdir()
        out.mkdir()
        (src / "solution.py").write_text(code, encoding="utf-8")
        (src / "test_solution.py").write_text(tests, encoding="utf-8")
        # The container runs as user 1000, which needs access on Linux.
        root.chmod(0o755)
        src.chmod(0o755)
        out.chmod(0o777)

        try:
            done = subprocess.run(
                _docker_command(name, src, out),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            return _empty_result(
                f"Tests did not finish within {timeout} seconds.", True
            )
        except FileNotFoundError:
            raise SandboxError("The docker command was not found.") from None

        if done.returncode == 125:
            raise SandboxError(done.stderr.strip())
        return _read_results(out, done.stdout + done.stderr)
