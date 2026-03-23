"""
Analyze Python source code with a networkx dependency graph and detect:
- ghost dependencies: names used but not resolved by imports/definitions
- zombie dependencies: imports that are never used
"""

import networkx as nx
import builtins
import keyword
import ast
import os

from typing import Any, Dict, List, Set, Tuple

PY_KEYWORDS: Set[str] = set(keyword.kwlist)
PY_BUILTINS: Set[str] = set(dir(builtins))

def is_valid_token(token: str) -> bool:
    """
    Decide whether a token is meaningful for dependency analysis.

    Args:
        token (str): Candidate identifier.

    Returns:
        bool: True when the token should be considered.
    """
    return (
        bool(token)
        and token not in PY_KEYWORDS
        and token not in PY_BUILTINS
        and len(token) > 1
        and not (token.startswith("__") and token.endswith("__"))
    )


def _collect_target_names(target: ast.AST) -> Set[str]:
    """
    Collect variable names bound by an assignment-like target.

    Args:
        target (ast.AST): Target node.

    Returns:
        Set[str]: Names bound by the target.
    """
    names: Set[str] = set()

    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            names.update(_collect_target_names(element))
    elif isinstance(target, ast.Starred):
        names.update(_collect_target_names(target.value))

    return names


def _collect_function_args(arguments: ast.arguments) -> Set[str]:
    """
    Collect parameter names from a function signature.

    Args:
        arguments (ast.arguments): Function arguments node.

    Returns:
        Set[str]: Parameter names.
    """
    names: Set[str] = set()

    for arg in arguments.posonlyargs:
        names.add(arg.arg)
    for arg in arguments.args:
        names.add(arg.arg)
    for arg in arguments.kwonlyargs:
        names.add(arg.arg)

    if arguments.vararg is not None:
        names.add(arguments.vararg.arg)

    if arguments.kwarg is not None:
        names.add(arguments.kwarg.arg)

    return names


def build_ast_graph(tree: ast.AST) -> nx.DiGraph:
    """
    Convert an AST into a NetworkX directed graph where each node is an AST
    node and edges represent parent → child relationships.

    Args:
        tree (ast.AST): Root of the parsed AST.

    Returns:
        nx.DiGraph: Graph whose nodes carry an ``ast_node`` attribute.
    """
    ast_graph: nx.DiGraph = nx.DiGraph()
    counter = 0

    # Use an explicit stack instead of ast.walk so traversal order stays BFS.
    stack = [(None, tree)]
    while stack:
        parent_id, node = stack.pop()
        node_id = counter
        counter += 1

        ast_graph.add_node(node_id, ast_node=node)
        if parent_id is not None:
            ast_graph.add_edge(parent_id, node_id)

        for child in ast.iter_child_nodes(node):
            stack.append((node_id, child))

    return ast_graph


def walk_ast_graph(ast_graph: nx.DiGraph):
    """
    Yield every AST node stored in the graph using topological order so that
    parents are always visited before their children — the same guarantee that
    ``ast.walk`` provides implicitly via BFS.

    Args:
        ast_graph (nx.DiGraph): Graph produced by ``build_ast_graph``.

    Yields:
        ast.AST: Each AST node in the graph.
    """
    for node_id in nx.topological_sort(ast_graph):
        yield ast_graph.nodes[node_id]["ast_node"]


def process_node(node: ast.AST, dependency_graph: nx.DiGraph, observations: Dict[str, Any]) -> None:
    """
    Process one AST node and update both observations and graph data.

    Args:
        node (ast.AST): Current AST node.
        dependency_graph (nx.DiGraph): Dependency graph being built.
        observations (Dict[str, Any]): Collected symbol tables.
    """
    if isinstance(node, ast.Import):
        for alias in node.names:
            module = alias.name.split(".")[0]
            observations["modules"].add(module)
            dependency_graph.add_node(module, label="module")

            if alias.asname:
                local_name = alias.asname
                observations["aliases"][local_name] = module
                observations["bindings"][local_name] = (module, "alias")
                dependency_graph.add_node(local_name, label="alias")
                dependency_graph.add_edge(local_name, module)

    elif isinstance(node, ast.ImportFrom):
        if node.module is None:
            return

        module = node.module.split(".")[0]
        observations["modules"].add(module)
        dependency_graph.add_node(module, label="module")

        for alias in node.names:
            if alias.name == "*":
                continue

            local_name = alias.asname or alias.name
            observations["bindings"][local_name] = (module, "imported_item")
            observations["imported_items"].add(local_name)
            dependency_graph.add_node(local_name, label="imported_item")
            dependency_graph.add_edge(local_name, module)

    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        observations["functions"].add(node.name)
        dependency_graph.add_node(node.name, label="function")

        for arg_name in _collect_function_args(node.args):
            observations["locals"].add(arg_name)
            if is_valid_token(arg_name) and not dependency_graph.has_node(arg_name):
                dependency_graph.add_node(arg_name, label="param")

    elif isinstance(node, ast.ClassDef):
        observations["classes"].add(node.name)
        dependency_graph.add_node(node.name, label="class")

    elif isinstance(node, ast.Assign):
        for target in node.targets:
            observations["locals"].update(_collect_target_names(target))

    elif isinstance(node, ast.AnnAssign):
        observations["locals"].update(_collect_target_names(node.target))

    elif isinstance(node, ast.AugAssign):
        observations["locals"].update(_collect_target_names(node.target))

    elif isinstance(node, (ast.For, ast.AsyncFor)):
        observations["locals"].update(_collect_target_names(node.target))

    elif isinstance(node, ast.With):
        for item in node.items:
            if item.optional_vars is not None:
                observations["locals"].update(_collect_target_names(item.optional_vars))

    elif isinstance(node, ast.ExceptHandler):
        if isinstance(node.name, str) and node.name:
            observations["locals"].add(node.name)

    elif isinstance(node, ast.NamedExpr):
        observations["locals"].update(_collect_target_names(node.target))

    elif isinstance(node, ast.comprehension):
        observations["locals"].update(_collect_target_names(node.target))

    elif hasattr(ast, "MatchAs") and isinstance(node, ast.MatchAs):
        if node.name:
            observations["locals"].add(node.name)

    elif hasattr(ast, "MatchStar") and isinstance(node, ast.MatchStar):
        if node.name:
            observations["locals"].add(node.name)

    elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
        observations["usages"].add(node.id)


def extract_tokens(filename: str) -> Dict[str, Any]:
    """
    Parse a Python file and collect observations.

    Builds a NetworkX graph from the AST and traverses it in topological order
    instead of using ``ast.walk``.

    Args:
        filename (str): Path to the Python file.

    Returns:
        Dict[str, Any]: Observations collected from the AST.
    """
    observations: Dict[str, Any] = {
        "modules": set(),
        "bindings": {},       # local name -> (module, kind)
        "imported_items": set(),
        "aliases": {},        # local alias -> module
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
    }

    with open(filename, "r", encoding="utf-8") as file:
        content = file.read()

    tree = ast.parse(content, filename=filename)

    # Build a NetworkX graph from the AST, then walk it via the graph.
    ast_graph = build_ast_graph(tree)
    dependency_graph = nx.DiGraph()

    for node in walk_ast_graph(ast_graph):
        process_node(node, dependency_graph, observations)

    return observations


def build_graph(filename: str, observations: Dict[str, Any]) -> nx.DiGraph:
    """
    Build the dependency graph from the collected observations.

    Args:
        filename (str): Path to the analyzed file.
        observations (Dict[str, Any]): Collected observations.

    Returns:
        nx.DiGraph: Dependency graph.
    """
    dependency_graph = nx.DiGraph()
    module_name = os.path.splitext(os.path.basename(filename))[0]

    for module in sorted(observations["modules"]):
        dependency_graph.add_node(module, label="module")

    for local_name, (module, kind) in observations["bindings"].items():
        dependency_graph.add_node(local_name, label=kind)
        dependency_graph.add_edge(local_name, module)

    for name in sorted(observations["functions"]):
        if not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="function")

    for name in sorted(observations["classes"]):
        if not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="class")

    for name in sorted(observations["locals"]):
        if name == module_name:
            continue
        if not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="local")

    internal_names = (
        observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
    )

    for name in sorted(observations["usages"]):
        if name in internal_names:
            continue
        if name in observations["aliases"]:
            if not dependency_graph.has_node(name):
                dependency_graph.add_node(name, label="alias")
            continue
        if name in observations["modules"]:
            if not dependency_graph.has_node(name):
                dependency_graph.add_node(name, label="module")
            continue
        if is_valid_token(name) and not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="usage")

    return dependency_graph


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


def sintax_check(filename: str) -> Tuple[nx.DiGraph, Dict[str, List[str]]]:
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
    dependency_graph, result = sintax_check(filename)

    print("result:", result)
    print("nodes:", list(dependency_graph.nodes(data=True)))
    print("edges:", list(dependency_graph.edges()))