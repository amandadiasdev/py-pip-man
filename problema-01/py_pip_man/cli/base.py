"""
Command-Line Interface for py_pip_man.
"""

import os
import sys

import click

from py_pip_man.cli.tui import main_menu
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

from py_pip_man.core.output.output_manager import export_results
from py_pip_man.cli.utils import plot_graph
from py_pip_man.gui.dashboard import iniciar_gui

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _extract_items(result_section):
    """
    Normalize result section to list of items.

    Supports both:
        - old format: List
        - new format: {"type": ..., "items": [...]}
    """
    if isinstance(result_section, dict):
        return result_section.get("items", [])
    return result_section or []


# ---------------------------------------------------------------------------
# Root group
# ---------------------------------------------------------------------------


@click.group()
@click.version_option(package_name="py_pip_man", prog_name="py_pip_man")
def cli() -> None:
    """
    py_pip_man — Python dependency analyzer
    """


# ---------------------------------------------------------------------------
# analyze command
# ---------------------------------------------------------------------------


@cli.command("analyze")
@click.argument("path", type=click.Path(exists=True))
@click.option("--graph", "show_graph", is_flag=True, default=False)
@click.option("--graph-edges", is_flag=True, default=False)
@click.option(
    "--output",
    type=click.Path(exists=False, dir_okay=True, file_okay=True),
    default=None,
)
def analyze_cmd(path: str, show_graph: bool, graph_edges: bool, output: str) -> None:
    click.echo(f"\n{bold('Analyzing:')} {cyan(os.path.abspath(path))}")

    try:
        dependency_graph, result = analyze_file(path)
    except Exception as exc:
        click.echo(red(f"\n✖  {exc}"), err=True)
        sys.exit(1)

    click.echo(format_result(result))

    if output:
        filepath, format = output.split(".", 1) if "." in output else (output, "json")
        export_results([result], filepath, format_type=format)

    if show_graph:
        plot_graph(dependency_graph)

    if show_graph or graph_edges:
        click.echo(format_graph_summary(dependency_graph))

    if graph_edges:
        edges = list(dependency_graph.edges())
        click.echo(section("Graph Edges"))
        for src, dst in edges:
            click.echo(f"  {cyan(src)}  →  {dst}")


# ---------------------------------------------------------------------------
# check command
# ---------------------------------------------------------------------------


@cli.command("check")
@click.argument("path", type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option("--graph", "show_graph", is_flag=True, default=False)
@click.option(
    "--output",
    type=click.Path(exists=False, dir_okay=True, file_okay=True),
    default=None,
)
def check_cmd(path: str, show_graph: bool, output: str) -> None:
    click.echo(f"\n{bold('Checking project:')} {cyan(os.path.abspath(path))}")

    try:
        dependency_graph, result = analyze_project(path)
    except Exception as exc:
        click.echo(red(f"\n✖  {exc}"), err=True)
        sys.exit(1)

    click.echo(format_result(result))

    if output:
        filepath, format = output.split(".", 1) if "." in output else (output, "json")
        export_results(result, filepath, format_type=format)

    if show_graph:
        click.echo(format_graph_summary(dependency_graph))
        plot_graph(dependency_graph)

    issues = (
        _extract_items(result.get("ghost_dependencies"))
        + _extract_items(result.get("zombie_dependencies"))
        + _extract_items(result.get("missing_dependencies"))
    )

    if issues:
        sys.exit(1)


# ---------------------------------------------------------------------------
# iterative menu
# ---------------------------------------------------------------------------
@cli.command("menu")
def menu_cmd() -> None:
    """
    Launch interactive menu.
    """
    main_menu()


# ---------------------------------------------------------------------------
# graph command
# ---------------------------------------------------------------------------


@cli.command("graph")
@click.argument("path", type=click.Path(exists=True))
@click.option("--edges", is_flag=True, default=False)
@click.option("--nodes", is_flag=True, default=False)
@click.option("--graph", "show_graph", is_flag=True, default=False)
def graph_cmd(path: str, edges: bool, nodes: bool, show_graph: bool) -> None:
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

    if show_graph:
        plot_graph(dependency_graph)

    if nodes:
        click.echo(section("Nodes"))
        for name, data in sorted(dependency_graph.nodes(data=True)):
            click.echo(f"  {cyan(name)}  [{dim(data.get('label', '?'))}]")

    if edges:
        click.echo(section("Edges"))
        for src, dst in sorted(dependency_graph.edges()):
            click.echo(f"  {cyan(src)}  →  {dst}")


@cli.command("gui")
def gui_cmd() -> None:
    """Launch graphical interface."""

    iniciar_gui()
