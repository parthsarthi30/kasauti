import ast
import json
import re


def extract_code(reply: str) -> str:
    """Take Python code out of a reply and check that it parses."""
    match = re.search(r"```(?:python)?[ \t]*\n(.*?)```", reply, re.DOTALL)
    code = (match.group(1) if match else reply).strip()
    if not code:
        raise ValueError("The reply contained no code.")
    ast.parse(code)
    return code + "\n"


def extract_json(reply: str) -> dict:
    """Take the JSON object out of a reply."""
    start, end = reply.find("{"), reply.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("The reply contained no JSON object.")
    return json.loads(reply[start : end + 1])
