import sys
import os

from py_pip_man.parsers.factory import parse_dependencies, parse_project


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <file-or-directory>")
        sys.exit(1)

    path = sys.argv[1]

    if os.path.isdir(path):
        dependency_graph, result = parse_project(path)
    else:
        dependency_graph, result = parse_dependencies(path)

    print("result:", result)
    print("nodes:", list(dependency_graph.nodes(data=True)))
    print("edges:", list(dependency_graph.edges()))


if __name__ == "__main__":
    main()