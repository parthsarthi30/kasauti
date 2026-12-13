from app.graph.nodes.analyser import analyse_spec
from app.graph.nodes.coder import write_code

state = {
    "spec": "Write second_largest(numbers: list[int]) that returns the second "
    "largest distinct value, or None if it does not exist.",
    "feedback": "",
    "code": "",
}

state.update(analyse_spec(state))
for requirement in state["requirements"]:
    print(requirement["id"], requirement["text"])
print("Questions:", state["questions"])

state.update(write_code(state))
with open("solution.py", "w", encoding="utf-8") as file:
    file.write(state["code"])
print("\n" + state["code"])
