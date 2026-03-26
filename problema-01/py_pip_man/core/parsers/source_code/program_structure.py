"""
AST-to-NetworkX bridge.

Converts a Python AST into a directed NetworkX graph so that the rest of
the pipeline can traverse it in a deterministic topological order instead of
relying on ``ast.walk``'s BFS.
"""

import ast

from networkx import DiGraph
from networkx import topological_sort


def build_ast_graph(tree: ast.AST) -> DiGraph:
    """
    Convert an AST into a NetworkX directed graph.

    Each node in the returned graph carries an ``ast_node`` attribute with
    the original :class:`ast.AST` instance.  Edges represent parent → child
    relationships.

    Args:
        tree: Root of the parsed AST.

    Returns:
        Directed graph whose nodes carry an ``ast_node`` attribute.
    """
    ast_graph: DiGraph = DiGraph()
    counter = 0

    # Explicit stack → BFS-like traversal without relying on ast.walk ordering.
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


def walk_ast_graph(ast_graph: DiGraph):
    """
    Yield every AST node stored in the graph using topological order.

    Parents are always visited before their children — the same guarantee
    that ``ast.walk`` provides implicitly via BFS.

    Args:
        ast_graph: Graph produced by :func:`build_ast_graph`.

    Yields:
        Each AST node in topological order.
    """
    for node_id in topological_sort(ast_graph):
        yield ast_graph.nodes[node_id]["ast_node"]
