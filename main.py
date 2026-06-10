# import collections
# if not hasattr(collections, 'Mapping'):
#     import collections.abc
#     collections.Mapping = collections.abc.Mapping

# from engine import FlowerExhibitionRobot

# engine = FlowerExhibitionRobot()
# engine.reset()
# engine.run()

# print(f"\nTotal states explored: {len(engine._all_nodes)}")
import collections
import sys

if not hasattr(collections, 'Mapping'):
    import collections.abc
    collections.Mapping = collections.abc.Mapping

from engine import FlowerExhibitionRobot


def find_goal(engine):
    for node in engine._all_nodes.values():
        pavilions_done = all(
            sum(pavilion["needs"].values()) == 0
            for pavilion in node["pavs"]
        )
        if pavilions_done and not node["carrying"]:
            return node
    return None


def build_solution_path(engine, goal):
    path = []
    current = goal

    while current is not None:
        path.append(current)
        current = engine._all_nodes.get(current["parent"])

    return list(reversed(path))


def format_load(carrying):
    if not carrying:
        return "empty"

    return ", ".join(
        f"{count}x {flower_type} ({color})"
        for (flower_type, color), count in sorted(carrying.items())
    )


def print_solution_to_terminal(engine):
    goal = find_goal(engine)
    if goal is None:
        print("No solution was found. Check output.txt for search details.")
        return

    path = build_solution_path(engine, goal)

    print("\nSOLUTION STEPS")
    print("=" * 78)
    for step, node in enumerate(path):
        print(
            f"{step:2d}. {node['action']:<48} "
            f"position=({node['rx']}, {node['ry']})"
        )
        print(f"    carrying: {format_load(dict(node['carrying']))}")

    print("=" * 78)
    print(f"Total cost: {goal['g']}")
    print(f"Total states explored: {len(engine._all_nodes)}")
    print("Full search tree: output.txt")


def main():
    with open("output.txt", "w", encoding="utf-8") as output_file:
        original_stdout = sys.stdout
        try:
            sys.stdout = output_file

            engine = FlowerExhibitionRobot()
            engine.reset()
            engine.run()

            print(f"\nTotal states explored: {len(engine._all_nodes)}")
        finally:
            sys.stdout = original_stdout

    print_solution_to_terminal(engine)


if __name__ == "__main__":
    main()
