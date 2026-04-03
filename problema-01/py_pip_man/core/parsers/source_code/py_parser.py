"""
Python source-file parser.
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
        "symbols": {},           # unified metadata layer
        "imported_items": set(),
        "aliases": {},
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
    }


def _attach_metadata(tree: ast.AST, observations: Dict[str, Any], filename: str) -> None:
    import_locations: Dict[str, int] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                import_locations[local] = node.lineno

        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                local = alias.asname or alias.name
                import_locations[local] = node.lineno

    for local_name, (module, kind) in observations["bindings"].items():
        observations["symbols"][local_name] = {
            "name": local_name,
            "module": module,
            "kind": kind,
            "file": filename,
            "line": import_locations.get(local_name),
            "version": None,
        }


def extract_tokens(filename: str) -> Dict[str, Any]:
    observations = _empty_observations()

    with open(filename, "r", encoding="utf-8") as fh:
        content = fh.read()

    tree = ast.parse(content, filename=filename)
    ast_graph = build_ast_graph(tree)
    dependency_graph = DiGraph()

    for node in walk_ast_graph(ast_graph):
        process_node(node, dependency_graph, observations)

    _attach_metadata(tree, observations, filename)

    return observations