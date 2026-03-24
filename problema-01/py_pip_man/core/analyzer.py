"""
Analyze Python source code with a networkx dependency graph and detect:
- ghost dependencies: names used but not resolved by imports/definitions
- zombie dependencies: imports that are never used
"""

import os

from networkx import DiGraph
from typing import Any, Dict, List, Set, Tuple

from py_pip_man.core.utils import is_valid_token
from py_pip_man.core.graph_logic import build_graph
from py_pip_man.parsers.py_parser import extract_tokens

def find_inconsistences(filename: str, observations: Dict[str, Any]) -> Dict[str, List[str]]:
    """
    Detect ghost and zombie dependencies.

    Args:
        filename (str): Path to the analyzed file.
        observations (Dict[str, Any]): Collected observations.

    Returns:
        Dict[str, List[str]]: Inconsistency report.
    """
    module_name = os.path.splitext(os.path.basename(filename))[0]

    resolved_usage: Set[str] = set(observations["usages"])

    # If an alias is used, the original module is considered used.
    for alias, module in observations["aliases"].items():
        if alias in observations["usages"]:
            resolved_usage.add(module)

    # If an imported item from a module is used, the source module is considered used.
    module_usage_map: Dict[str, Set[str]] = {}
    for local_name, (module, kind) in observations["bindings"].items():
        module_usage_map.setdefault(module, set()).add(local_name)

    for module, local_names in module_usage_map.items():
        if local_names & observations["usages"]:
            resolved_usage.add(module)

    known_names = (
        observations["modules"]
        | set(observations["bindings"].keys())
        | observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
    )

    ghost_dependencies = sorted(
        name for name in observations["usages"]
        if name not in known_names and is_valid_token(name)
    )

    zombie_dependencies: Set[str] = set()

    for module in observations["modules"]:
        if module not in resolved_usage:
            zombie_dependencies.add(module)

    for local_name, (module, kind) in observations["bindings"].items():
        if kind == "alias":
            if local_name not in observations["usages"]:
                zombie_dependencies.add(module)
        elif kind == "imported_item":
            if local_name not in observations["usages"]:
                zombie_dependencies.add(local_name)

    return {
        "ghost_dependencies": ghost_dependencies,
        "zombie_dependencies": sorted(zombie_dependencies),
    }


def syntax_check(filename: str) -> Tuple[DiGraph, Dict[str, List[str]]]:
    """
    Analyze a Python file and return the dependency graph plus inconsistencies.

    Args:
        filename (str): Path to the Python file.

    Returns:
        Tuple[nx.DiGraph, Dict[str, List[str]]]:
            Dependency graph and inconsistency report.
    """
    observations = extract_tokens(filename)
    dependency_graph = build_graph(filename, observations)
    result = find_inconsistences(filename, observations)
    return dependency_graph, result


if __name__ == "__main__":
    filename = "syntax_checker.py"
    dependency_graph, result = syntax_check(filename)

    print("result:", result)
    print("nodes:", list(dependency_graph.nodes(data=True)))
    print("edges:", list(dependency_graph.edges()))