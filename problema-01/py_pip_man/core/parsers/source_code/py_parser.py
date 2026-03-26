"""
Python source-file parser.

Walks a file's AST via a NetworkX graph and fills an observations dictionary
that all analyzers consume.
"""

import ast

from networkx import DiGraph
from typing import Any, Dict

from py_pip_man.core.parsers.source_code.program_structure import (
    build_ast_graph,
    walk_ast_graph,
)
from py_pip_man.core.parsers.source_code.handlers import process_node


def _empty_observations() -> Dict[str, Any]:
    return {
        "modules": set(),
        "bindings": {},          # local_name -> (module, kind)
        "imported_items": set(),
        "aliases": {},           # local_alias -> module
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
    }


def extract_tokens(filename: str) -> Dict[str, Any]:
    """
    Parse a Python file and collect observations.

    Builds a NetworkX graph from the AST and traverses it in topological
    order instead of using ``ast.walk``.

    Args:
        filename: Path to the Python file.

    Returns:
        Observations collected from the AST.
    """
    observations = _empty_observations()

    with open(filename, "r", encoding="utf-8") as fh:
        content = fh.read()

    tree = ast.parse(content, filename=filename)
    ast_graph = build_ast_graph(tree)
    dependency_graph = DiGraph()

    for node in walk_ast_graph(ast_graph):
        process_node(node, dependency_graph, observations)

    return observations
