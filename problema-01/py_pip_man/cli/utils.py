"""
CLI formatting helpers for py_pip_man.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping
import os

import click

import matplotlib.pyplot as plt
import networkx as nx
import sys

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------


def bold(text: str) -> str:
    return click.style(text, bold=True)


def cyan(text: str) -> str:
    return click.style(text, fg="cyan")


def red(text: str) -> str:
    return click.style(text, fg="red")


def green(text: str) -> str:
    return click.style(text, fg="green")


def dim(text: str) -> str:
    return click.style(text, dim=True)


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------


def section(title: str) -> str:
    bar = "─" * max(10, len(title) + 4)
    return f"\n{bar}\n  {title}\n{bar}"


# ✅ RESTORED (fixes your crash)
def bullet_list(items: Iterable[Any]) -> str:
    lines = []
    for item in items:
        lines.append(f"  • {item}")
    return "\n".join(lines) if lines else dim("  (none)")


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------


def _normalize_result_section(section_value: Any) -> list[dict[str, Any]]:
    if section_value is None:
        return []

    if isinstance(section_value, dict):
        return section_value.get("items", []) or []

    if isinstance(section_value, list):
        return section_value

    return []


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def _shorten_path(path: str | None) -> str | None:
    if not path:
        return None
    try:
        return os.path.relpath(path)
    except Exception:
        return path


def _format_item(item: Any) -> str:
    if isinstance(item, str):
        return item

    if not isinstance(item, dict):
        return str(item)

    meta_lines = []
    for key in item:

        if key in {
            "name",
            "file",
            "line",
            "version",
            "module",
            "kind",
            "installed_version",
            "latest_version",
        }:
            continue

        if not key.startswith("_"):
            meta_lines.append(dim(f"    {key}: {item[key]}"))

    name = item.get("name", "?")
    file = _shorten_path(item.get("file"))
    line = item.get("line")

    main = cyan(str(name))

    installed = item.get("installed_version")
    latest = item.get("latest_version")
    if installed and latest:
        if installed != latest:
            status_line = f"  Installed: {installed} | Latest: {latest} -> Status: {red('❌ outdated')}"
        else:
            status_line = f"  Installed: {installed} | Latest: {latest} -> Status: {green('✅ up to date')}"
        return f"{main}\n{status_line}"

    if file:
        location = f"{file}"
        if line is not None:
            location += f":{line}"
        meta_lines.append(dim(f"    at: {location}"))

    if not meta_lines:
        return f"{main}"

    return "\n".join([f"{main}"] + meta_lines)


# ---------------------------------------------------------------------------
# Result formatting
# ---------------------------------------------------------------------------


def format_result(result: Mapping[str, Any]) -> str:
    sections = [
        ("👻  Ghost Dependencies", result.get("ghost_dependencies")),
        ("🧟  Zombie Dependencies", result.get("zombie_dependencies")),
        ("❌  Missing Dependencies", result.get("missing_dependencies")),
        ("🗑️   Unused Dependencies", result.get("unused_dependencies")),
        ("📦  Declared Dependencies", result.get("declared_dependencies")),
        ("🕰️  Status Dependencies", result.get("outdated_dependencies")),
    ]

    output: list[str] = []

    for title, section_value in sections:
        if section_value is None:
            continue

        items = _normalize_result_section(section_value)

        output.append(section(title))

        if not items:
            output.append(dim("  (none)"))
            continue

        for item in items:
            formatted = _format_item(item)
            lines = formatted.split("\n")

            output.append(f"  • {lines[0]}")
            for line in lines[1:]:
                output.append(line)

    return "\n".join(output)


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------


def format_graph_summary(graph: Any) -> str:
    try:
        return (
            section("Graph Summary")
            + f"\n  Nodes: {graph.number_of_nodes()}\n  Edges: {graph.number_of_edges()}"
        )
    except Exception:
        return section("Graph Summary") + "\n" + dim("  (unavailable)")


def plot_graph(graph) -> None:
    stdlib = sys.stdlib_module_names

    external_modules = {
        n
        for n, d in graph.nodes(data=True)
        if d.get("label") == "module" and n not in stdlib
    }

    file_graph = nx.DiGraph()

    for src, dst in graph.edges():
        if dst in external_modules:
            file_graph.add_node(src, label="file")
            file_graph.add_node(dst, label="module")
            file_graph.add_edge(src, dst)

    colors = [
        "lightgreen" if d.get("label") == "file" else "lightblue"
        for _, d in file_graph.nodes(data=True)
    ]

    plt.figure(figsize=(12, 8))
    pos = nx.spring_layout(file_graph, seed=42, k=2)
    nx.draw(
        file_graph,
        pos,
        with_labels=True,
        node_color=colors,
        edge_color="gray",
        node_size=3000,
        font_size=9,
        arrows=True,
    )
    plt.title("Files → External Dependencies")
    plt.show()
