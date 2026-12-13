"""C6: static analysis. analyse(code) -> list[Finding].

Code kabhi execute nahi hota, sirf Ruff, mypy, Bandit aur Radon se padha jaata hai.
"""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from app.contracts import Finding

FILE_NAME = "solution.py"
TOOL_TIMEOUT_SECONDS = 60
COMPLEXITY_LIMIT = 10  # isse upar ho tabhi Radon finding

_MYPY_LINE = re.compile(
    r"^solution\.py:(?P<line>\d+):(?:\d+:)?\s*(?P<level>error|note|warning):\s*(?P<msg>.*?)"
    r"(?:\s+\[(?P<code>[\w-]+)\])?$"
)


class AnalysisToolError(RuntimeError):
    """Koi tool install nahi hai ya time out ho gaya."""


def _run(tool: str, args: list[str], cwd: Path) -> str:
    """Tool ko `python -m` se chalao (PATH par depend nahi) aur stdout lautao.

    Ruff, mypy, Bandit findings milne par non-zero exit dete hain, isliye
    return code ko error nahi maante. Sirf tool na milne par error uthate hain.
    """
    cmd = [sys.executable, "-m", tool, *args]
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=TOOL_TIMEOUT_SECONDS,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONUTF8": "1"},
        )
    except subprocess.TimeoutExpired as exc:
        raise AnalysisToolError(
            f"{tool} {TOOL_TIMEOUT_SECONDS}s mein khatam nahi hua"
        ) from exc
    if "No module named" in proc.stderr and tool in proc.stderr:
        raise AnalysisToolError(f"{tool} install nahi hai: pip install {tool}")
    if proc.returncode not in (0, 1) and not proc.stdout.strip():
        raise AnalysisToolError(f"{tool} fail hua: {proc.stderr.strip()[-500:]}")
    return proc.stdout


def _ruff(cwd: Path) -> list[Finding]:
    # --isolated + --select: version ya local config se result na badle
    out = _run(
        "ruff",
        [
            "check",
            "--isolated",
            "--select",
            "E4,E7,E9,F,W",
            "--output-format",
            "json",
            "--no-cache",
            "--ignore-noqa",
            FILE_NAME,
        ],
        cwd,
    )
    findings: list[Finding] = []
    for item in json.loads(out or "[]"):
        code = item.get("code") or "ruff"
        # F (pyflakes) asli bug dikhate hain, baaki style hai
        severity = "medium" if code.startswith(("F", "E9")) else "low"
        findings.append(
            Finding(
                tool="ruff",
                severity=severity,
                line=item["location"]["row"],
                code=code,
                message=item["message"],
            )
        )
    return findings


def _mypy(cwd: Path) -> list[Finding]:
    out = _run(
        "mypy",
        [
            "--show-error-codes",
            "--no-error-summary",
            "--ignore-missing-imports",
            "--no-color-output",
            "--cache-dir",
            os.devnull,
            FILE_NAME,
        ],
        cwd,
    )
    findings: list[Finding] = []
    for raw in out.splitlines():
        m = _MYPY_LINE.match(raw.strip())
        if not m or m["level"] == "note":
            continue
        findings.append(
            Finding(
                tool="mypy",
                severity="medium",  # mypy ki output mein severity nahi hoti
                line=int(m["line"]),
                code=m["code"] or "mypy",
                message=m["msg"],
            )
        )
    return findings


def _bandit(cwd: Path) -> list[Finding]:
    out = _run("bandit", ["-f", "json", "-q", "--ignore-nosec", FILE_NAME], cwd)
    findings: list[Finding] = []
    for item in json.loads(out or "{}").get("results", []):
        findings.append(
            Finding(
                tool="bandit",
                severity=item["issue_severity"].lower(),  # LOW/MEDIUM/HIGH
                line=item["line_number"],
                code=item["test_id"],
                message=item["issue_text"],
            )
        )
    return findings


def _radon(cwd: Path) -> list[Finding]:
    out = _run("radon", ["cc", "-j", FILE_NAME], cwd)
    findings: list[Finding] = []
    for blocks in json.loads(out or "{}").values():
        if not isinstance(blocks, list):  # parse error par dict aata hai
            continue
        for b in blocks:
            if b["complexity"] <= COMPLEXITY_LIMIT:
                continue
            findings.append(
                Finding(
                    tool="radon",
                    severity="medium" if b["complexity"] > 20 else "low",
                    line=b["lineno"],
                    code=f"CC{b['complexity']}",
                    message=f"{b['name']} ki cyclomatic complexity {b['complexity']} hai "
                    f"(limit {COMPLEXITY_LIMIT})",
                )
            )
    return findings


def analyse(code: str) -> list[Finding]:
    """Code par Ruff, mypy, Bandit aur Radon chalao aur sab findings ek list mein do."""
    try:
        ast.parse(code)
    except SyntaxError as exc:
        # Syntax galat ho toh baaki tools ka output bekaar hai
        return [
            Finding(
                tool="ruff",
                severity="high",
                line=exc.lineno or 1,
                code="E999",
                message=f"SyntaxError: {exc.msg}",
            )
        ]

    with tempfile.TemporaryDirectory(prefix="kasauti_analyse_") as tmp:
        cwd = Path(tmp)
        (cwd / FILE_NAME).write_text(code, encoding="utf-8")
        findings = _ruff(cwd) + _mypy(cwd) + _bandit(cwd) + _radon(cwd)

    findings.sort(key=lambda f: (f["line"], f["tool"]))
    return findings
