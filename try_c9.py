from app.graph.nodes.judge import judge_code

state = {
    "requirements": [
        {"id": "R1", "text": "add(a, b) returns the sum of a and b."},
        {
            "id": "R2",
            "text": "add(a, b) raises ValueError if either number is negative.",
        },
    ],
    "code": "def add(a, b):\n    return a + b\n",
}

for item in judge_code(state)["judgements"]:
    verdict = "PASS" if item["score"] >= 0.7 else "FAIL"
    print(item["requirement_id"], verdict, item["score"], item["reason"])
