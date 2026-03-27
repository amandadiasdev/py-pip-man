"""
CLI utility helpers.

Pure formatting functions — no I/O side-effects so they are trivially
testable and reusable.
"""

from typing import Any, Dict, List


# ANSI colour codes
_RESET  = "\033[0m"
_BOLD   = "\033[1m"
_RED    = "\033[91m"
_YELLOW = "\033[93m"
_GREEN  = "\033[92m"
_CYAN   = "\033[96m"
_DIM    = "\033[2m"


def _colour(text: str, code: str) -> str:
    return f"{code}{text}{_RESET}"


def bold(text: str) -> str:
    return _colour(text, _BOLD)


def red(text: str) -> str:
    return _colour(text, _RED)


def yellow(text: str) -> str:
    return _colour(text, _YELLOW)


def green(text: str) -> str:
    return _colour(text, _GREEN)


def cyan(text: str) -> str:
    return _colour(text, _CYAN)


def dim(text: str) -> str:
    return _colour(text, _DIM)


def section(title: str) -> str:
    """Return a formatted section header."""
    bar = "─" * (len(title) + 4)
    return f"\n{bold(cyan(bar))}\n  {bold(title)}\n{bold(cyan(bar))}"


def bullet_list(items: List[str], colour_fn=None) -> str:
    """Render a list of items as indented bullets."""
    if not items:
        return dim("  (none)")
    lines = []
    for item in items:
        label = colour_fn(item) if colour_fn else item
        lines.append(f"  • {label}")
    return "\n".join(lines)


def format_result(result: Dict[str, Any]) -> str:
    """
    Format an analysis result dict into a human-readable report string.

    Args:
        result: Dict returned by ``analyze_file`` or ``analyze_project``.

    Returns:
        Formatted multi-line string ready to be printed.
    """
    parts: List[str] = []

    _SECTIONS = [
        ("ghost_dependencies",   "👻  Ghost Dependencies",   yellow),
        ("zombie_dependencies",  "🧟  Zombie Dependencies",  red),
        ("missing_dependencies", "❌  Missing Dependencies", red),
        ("unused_dependencies",  "🗑️   Unused Dependencies",  yellow),
    ]

    any_issues = False

    for key, title, colour_fn in _SECTIONS:
        if key not in result:
            continue
        items: List[str] = result[key]
        parts.append(section(title))
        parts.append(bullet_list(items, colour_fn))
        if items:
            any_issues = True

    if not any_issues:
        parts.append(f"\n{green('✔  No issues found.')}")

    return "\n".join(parts)


def format_graph_summary(graph) -> str:
    """Return a brief summary of the dependency graph."""
    n_nodes = graph.number_of_nodes()
    n_edges = graph.number_of_edges()
    return (
        f"\n{bold('Dependency graph:')} "
        f"{cyan(str(n_nodes))} nodes, {cyan(str(n_edges))} edges"
    )
