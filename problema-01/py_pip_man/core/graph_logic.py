"""
Module responsible for building the dependency graph from the collected observations and performing the syntax check.
"""

import ast
import os

from py_pip_man.core.utils import add_labeled_nodes, is_valid_token
from networkx import DiGraph, topological_sort

from typing import Any, Dict

def walk_ast_graph(ast_graph: DiGraph):
    """
    Yield every AST node stored in the graph using topological order so that
    parents are always visited before their children — the same guarantee that
    ``ast.walk`` provides implicitly via BFS.

    Args:
        ast_graph (nx.DiGraph): Graph produced by ``build_ast_graph``.

    Yields:
        ast.AST: Each AST node in the graph.
    """
    for node_id in topological_sort(ast_graph):
        yield ast_graph.nodes[node_id]["ast_node"]

def build_ast_graph(tree: ast.AST) -> DiGraph:
    """
    Convert an AST into a NetworkX directed graph where each node is an AST
    node and edges represent parent → child relationships.

    Args:
        tree (ast.AST): Root of the parsed AST.

    Returns:
        nx.DiGraph: Graph whose nodes carry an ``ast_node`` attribute.
    """
    ast_graph: DiGraph = DiGraph()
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

def build_graph(filename: str, observations: Dict[str, Any]) -> DiGraph:
    """
    Build the dependency graph from the collected observations.

    Args:
        filename (str): Path to the analyzed file.
        observations (Dict[str, Any]): Collected observations.

    Returns:
        nx.DiGraph: Dependency graph.
    """
    dependency_graph = DiGraph()
    module_name = os.path.splitext(os.path.basename(filename))[0]

    add_labeled_nodes(dependency_graph, observations["modules"], "module")

    for local_name, (module, kind) in observations["bindings"].items():
        dependency_graph.add_node(local_name, label=kind)
        dependency_graph.add_edge(local_name, module)

    add_labeled_nodes(dependency_graph, observations["functions"], "function")
    add_labeled_nodes(dependency_graph, observations["classes"], "class")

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
        if name in internal_names or not is_valid_token(name):
            continue
        elif name in observations["aliases"]:
            add_labeled_nodes(dependency_graph, [name], "alias")
        elif name in observations["modules"]:
            add_labeled_nodes(dependency_graph, [name], "module")
        elif is_valid_token(name):
            add_labeled_nodes(dependency_graph, [name], "usage")

    return dependency_graph