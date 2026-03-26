"""
Utility helpers for source-code analysis.

Provides:
- Token validation (is_valid_token)
- NetworkX graph node helpers (add_labeled_nodes)
- AST argument / target collectors
"""

import ast
import builtins
import keyword

from networkx import DiGraph
from typing import List, Set

PY_KEYWORDS: Set[str] = set(keyword.kwlist)
PY_BUILTINS: Set[str] = set(dir(builtins))


def is_valid_token(token: str) -> bool:
    """
    Decide whether a token is meaningful for dependency analysis.

    A token is *invalid* if it is:
    - empty
    - a Python keyword
    - a built-in name
    - a single character
    - a dunder (``__name__``)

    Args:
        token: Candidate identifier.

    Returns:
        ``True`` when the token should be considered.
    """
    return (
        bool(token)
        and token not in PY_KEYWORDS
        and token not in PY_BUILTINS
        and len(token) > 1
        and not (token.startswith("__") and token.endswith("__"))
    )


def add_labeled_nodes(graph: DiGraph, name_list: List[str], label: str) -> None:
    """Add nodes with a ``label`` attribute if they do not already exist."""
    for name in sorted(name_list):
        if not graph.has_node(name):
            graph.add_node(name, label=label)


def collect_target_names(target: ast.AST) -> Set[str]:
    """
    Recursively collect variable names bound by an assignment-like target.

    Handles :class:`ast.Name`, :class:`ast.Tuple`, :class:`ast.List`, and
    :class:`ast.Starred`.

    Args:
        target: Target node.

    Returns:
        Names bound by the target.
    """
    names: Set[str] = set()

    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            names.update(collect_target_names(element))
    elif isinstance(target, ast.Starred):
        names.update(collect_target_names(target.value))

    return names


def collect_function_args(arguments: ast.arguments) -> Set[str]:
    """
    Collect parameter names from a function signature.

    Args:
        arguments: Function arguments node.

    Returns:
        Parameter names.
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
