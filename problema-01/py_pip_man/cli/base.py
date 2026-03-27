"""
Command-Line Interface for py_pip_man.

Commands
--------
analyze     Analyze a single file (Python or requirements).
check       Analyze an entire project directory.
graph       Print the raw dependency graph of a file or project.

Usage examples::

    python -m py_pip_man analyze path/to/module.py
    python -m py_pip_man check path/to/project/
    python -m py_pip_man graph path/to/module.py --show-edges
"""

import os
import sys

import click

from py_pip_man.core.analyzers.coordinator import analyze_file, analyze_project
from py_pip_man.cli.utils import (
    format_result,
    format_graph_summary,
    bold,
    cyan,
    red,
    green,
    dim,
    section,
    bullet_list,
)


# ---------------------------------------------------------------------------
# Root group
# ---------------------------------------------------------------------------

@click.group()
@click.version_option(package_name="py_pip_man", prog_name="py_pip_man")
def cli() -> None:
    """
    \b
    py_pip_man — Python dependency analyzer
    ----------------------------------------
    Detect ghost imports, zombie imports, missing and unused packages.
    """


# ---------------------------------------------------------------------------
# analyze command
# ---------------------------------------------------------------------------

@cli.command("analyze")
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--graph", "show_graph", is_flag=True, default=False,
    help="Print a summary of the dependency graph.",
)
@click.option(
    "--graph-edges", is_flag=True, default=False,
    help="Print all graph edges (implies --graph).",
)
def analyze_cmd(path: str, show_graph: bool, graph_edges: bool) -> None:
    """
    Analyze a single Python or requirements file.

    \b
    PATH  Path to the .py, requirements.txt, or pyproject.toml file.
    """
    click.echo(f"\n{bold('Analyzing:')} {cyan(os.path.abspath(path))}")

    try:
        dependency_graph, result = analyze_file(path)
    except ValueError as exc:
        click.echo(red(f"\n✖  {exc}"), err=True)
        sys.exit(1)
    except SyntaxError as exc:
        click.echo(red(f"\n✖  Syntax error in {path}: {exc}"), err=True)
        sys.exit(1)

    click.echo(format_result(result))

    if show_graph or graph_edges:
        click.echo(format_graph_summary(dependency_graph))

    if graph_edges:
        edges = list(dependency_graph.edges())
        click.echo(section("Graph Edges"))
        if edges:
            for src, dst in edges:
                click.echo(f"  {cyan(src)}  →  {dst}")
        else:
            click.echo(dim("  (no edges)"))


# ---------------------------------------------------------------------------
# check command
# ---------------------------------------------------------------------------

@cli.command("check")
@click.argument("path", type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option(
    "--graph", "show_graph", is_flag=True, default=False,
    help="Print a summary of the dependency graph.",
)
def check_cmd(path: str, show_graph: bool) -> None:
    """
    Analyze an entire project directory.

    \b
    PATH  Path to the project root directory.

    Detects:
      • Ghost dependencies (used but not imported)
      • Zombie dependencies (imported but not used)
      • Missing dependencies (used but not in requirements)
      • Unused dependencies (in requirements but not used)
    """
    click.echo(f"\n{bold('Checking project:')} {cyan(os.path.abspath(path))}")

    try:
        dependency_graph, result = analyze_project(path)
    except Exception as exc:
        click.echo(red(f"\n✖  {exc}"), err=True)
        sys.exit(1)

    click.echo(format_result(result))

    if show_graph:
        click.echo(format_graph_summary(dependency_graph))

    # Exit with non-zero status when issues are found (useful in CI).
    issues = (
        result.get("ghost_dependencies", [])
        + result.get("zombie_dependencies", [])
        + result.get("missing_dependencies", [])
    )
    if issues:
        sys.exit(1)


# ---------------------------------------------------------------------------
# graph command
# ---------------------------------------------------------------------------

@cli.command("graph")
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--edges", is_flag=True, default=False,
    help="Print every edge in addition to the summary.",
)
@click.option(
    "--nodes", is_flag=True, default=False,
    help="Print every node with its label.",
)
def graph_cmd(path: str, edges: bool, nodes: bool) -> None:
    """
    Print the dependency graph for a file or project directory.

    \b
    PATH  Path to a .py file or project root directory.
    """
    click.echo(f"\n{bold('Building graph for:')} {cyan(os.path.abspath(path))}")

    try:
        if os.path.isdir(path):
            dependency_graph, _ = analyze_project(path)
        else:
            dependency_graph, _ = analyze_file(path)
    except Exception as exc:
        click.echo(red(f"\n✖  {exc}"), err=True)
        sys.exit(1)

    click.echo(format_graph_summary(dependency_graph))

    if nodes:
        click.echo(section("Nodes"))
        node_items = sorted(dependency_graph.nodes(data=True), key=lambda x: x[0])
        for name, data in node_items:
            label = data.get("label", "?")
            click.echo(f"  {cyan(name)}  [{dim(label)}]")

    if edges:
        click.echo(section("Edges"))
        edge_list = sorted(dependency_graph.edges(), key=lambda e: (e[0], e[1]))
        if edge_list:
            for src, dst in edge_list:
                click.echo(f"  {cyan(src)}  →  {dst}")
        else:
            click.echo(dim("  (no edges)"))
