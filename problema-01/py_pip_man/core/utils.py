
import builtins
import keyword

from networkx import DiGraph
from typing import List, Set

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

def add_labeled_nodes(graph: DiGraph, name_list: List[str], label: str) -> None:
    for name in sorted(name_list):
        if not graph.has_node(name):
            graph.add_node(name, label=label)