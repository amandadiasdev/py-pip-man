"""
AST node handlers.

Each ``handle_*`` function processes a specific AST node type and mutates
the *observations* dictionary in-place.  A DISPATCH table maps AST node
types to their handlers so callers can use a single ``process_node`` call
instead of a long ``if/elif`` chain (Open/Closed Principle).
"""

import ast

from networkx import DiGraph
from typing import Any, Callable, Dict, Type

from py_pip_man.core.parsers.source_code.utils import (
    is_valid_token,
    collect_target_names,
    collect_function_args,
)

# ---------------------------------------------------------------------------
# Individual handlers
# ---------------------------------------------------------------------------


def handle_import(node: ast.Import, graph: DiGraph, obs: Dict[str, Any]) -> None:
    for alias in node.names:
        module = alias.name.split(".")[0]
        obs["modules"].add(module)
        graph.add_node(module, label="module")

        if alias.asname:
            local_name = alias.asname
            obs["aliases"][local_name] = module
            obs["bindings"][local_name] = (module, "alias")
            graph.add_node(local_name, label="alias")
            graph.add_edge(local_name, module)


def handle_import_from(
    node: ast.ImportFrom, graph: DiGraph, obs: Dict[str, Any]
) -> None:
    if node.level > 0:
        return

    if node.module is None:
        return

    module = node.module.split(".")[0]

    if module == "__future__":
        return

    obs["modules"].add(module)
    graph.add_node(module, label="module")

    for alias in node.names:
        if alias.name == "*":
            continue

        local_name = alias.asname or alias.name
        obs["bindings"][local_name] = (module, "imported_item")
        obs["imported_items"].add(local_name)
        graph.add_node(local_name, label="imported_item")
        graph.add_edge(local_name, module)


def handle_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    graph: DiGraph,
    obs: Dict[str, Any],
) -> None:
    obs["functions"].add(node.name)
    graph.add_node(node.name, label="function")

    for arg_name in collect_function_args(node.args):
        obs["locals"].add(arg_name)
        if is_valid_token(arg_name) and not graph.has_node(arg_name):
            graph.add_node(arg_name, label="param")


def handle_class(node: ast.ClassDef, graph: DiGraph, obs: Dict[str, Any]) -> None:
    obs["classes"].add(node.name)
    graph.add_node(node.name, label="class")


def handle_assign_like(node: ast.AST, graph: DiGraph, obs: Dict[str, Any]) -> None:
    targets = getattr(node, "targets", None) or [getattr(node, "target", None)]
    for target in targets:
        if target is not None:
            obs["locals"].update(collect_target_names(target))


def handle_for(
    node: ast.For | ast.AsyncFor, graph: DiGraph, obs: Dict[str, Any]
) -> None:
    obs["locals"].update(collect_target_names(node.target))


def handle_with(node: ast.With, graph: DiGraph, obs: Dict[str, Any]) -> None:
    for item in node.items:
        if item.optional_vars is not None:
            obs["locals"].update(collect_target_names(item.optional_vars))


def handle_except(node: ast.ExceptHandler, graph: DiGraph, obs: Dict[str, Any]) -> None:
    if isinstance(node.name, str) and node.name:
        obs["locals"].add(node.name)


def handle_name(node: ast.Name, graph: DiGraph, obs: Dict[str, Any]) -> None:
    if isinstance(node.ctx, ast.Load):
        obs["usages"].add(node.id)


def handle_attribute(node: ast.Attribute, graph: DiGraph, obs: Dict[str, Any]) -> None:
    if isinstance(node.value, ast.Name):
        obs["usages"].add(node.value.id)


# ---------------------------------------------------------------------------
# Dispatch table  (Open/Closed: add new node types here without touching
# the parser or the analyzers)
# ---------------------------------------------------------------------------

DISPATCH: Dict[Type[ast.AST], Callable] = {
    ast.Import: handle_import,
    ast.ImportFrom: handle_import_from,
    ast.FunctionDef: handle_function,
    ast.AsyncFunctionDef: handle_function,
    ast.ClassDef: handle_class,
    ast.Assign: handle_assign_like,
    ast.AnnAssign: handle_assign_like,
    ast.AugAssign: handle_assign_like,
    ast.NamedExpr: handle_assign_like,
    ast.comprehension: handle_assign_like,
    ast.For: handle_for,
    ast.AsyncFor: handle_for,
    ast.With: handle_with,
    ast.ExceptHandler: handle_except,
    ast.Name: handle_name,
    ast.Attribute: handle_attribute,
}


def process_node(node: ast.AST, graph: DiGraph, observations: Dict[str, Any]) -> None:
    """
    Dispatch an AST node to its handler (if one is registered).

    Args:
        node: AST node to process.
        graph: Dependency graph being built.
        observations: Mutable observations dictionary.
    """
    handler = DISPATCH.get(type(node))
    if handler:
        handler(node, graph, observations)
