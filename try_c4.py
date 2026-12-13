from app.graph.nodes.analyser import analyse_spec
from app.graph.nodes.test_writer import write_tests

state = {
    "spec": "Write second_largest(numbers: list[int]) that returns the second "
    "largest distinct value, or None if it does not exist.",
}

state.update(analyse_spec(state))
state.update(write_tests(state))

with open("test_solution.py", "w", encoding="utf-8") as file:
    file.write(state["tests"])
print(state["tests"])
