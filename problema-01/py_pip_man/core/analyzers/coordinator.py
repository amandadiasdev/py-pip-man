"""
Analysis coordinator.

Orchestrates parsers and analyzers so that callers (CLI, GUI, tests) only
need to call ``analyze_file`` or ``analyze_project``.

Responsibilities
----------------
- Select the right parser (source vs. requirements).
- Build the NetworkX dependency graph.
- Run ghost / zombie / missing / unused analyzers.
- Return a unified result dict.

This module follows the Single-Responsibility Principle: it *coordinates*
but does not implement any analysis logic itself.
"""

import os
import sys

from networkx import DiGraph, compose
from typing import Any, Dict, List, Set, Tuple

from py_pip_man.config import (
    DEFAULT_IGNORED_DIRS,
    DEFAULT_IGNORED_FILES,
    SUPPORTED_PY_EXTENSIONS,
    SUPPORTED_REQ_FILES,
)
from py_pip_man.core.parsers.source_code.py_parser import (
    extract_tokens as py_extract_tokens,
)
from py_pip_man.core.parsers.dependencies.factory import (
    extract_tokens as req_extract_tokens,
)
from py_pip_man.core.parsers.source_code.utils import is_valid_token, add_labeled_nodes
from py_pip_man.core.analyzers.import_analyzers import ghost_analyzer as import_ghost
from py_pip_man.core.analyzers.import_analyzers import zombie_analyzer as import_zombie
from py_pip_man.core.analyzers.usage_analyzers import ghost_analyzer as usage_ghost
from py_pip_man.core.analyzers.usage_analyzers import zombie_analyzer as usage_zombie


# ---------------------------------------------------------------------------
# File-type helpers
# ---------------------------------------------------------------------------

def _is_python_file(filename: str) -> bool:
    return os.path.splitext(filename)[1] in SUPPORTED_PY_EXTENSIONS


def _is_requirements_file(filename: str) -> bool:
    return os.path.basename(filename) in SUPPORTED_REQ_FILES


# ---------------------------------------------------------------------------
# .gitignore / ignore helpers
# ---------------------------------------------------------------------------

def _load_gitignore(root: str) -> Set[str]:
    gitignore_path = os.path.join(root, ".gitignore")
    patterns: Set[str] = set()

    if not os.path.exists(gitignore_path):
        return patterns

    with open(gitignore_path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.endswith("/"):
                line = line[:-1]
            patterns.add(line)

    return patterns


def _should_ignore(path: str, root: str, ignore_patterns: Set[str]) -> bool:
    rel_path = os.path.relpath(path, root)
    parts = rel_path.split(os.sep)

    for part in parts:
        if part in DEFAULT_IGNORED_DIRS or part in ignore_patterns:
            return True

    basename = os.path.basename(path)
    return basename in DEFAULT_IGNORED_FILES or basename in ignore_patterns


# ---------------------------------------------------------------------------
# stdlib / local-module helpers
# ---------------------------------------------------------------------------

def _is_stdlib(module: str) -> bool:
    return module in sys.builtin_module_names or module in getattr(
        sys, "stdlib_module_names", set()
    )


def _is_local_module(module: str, root: str) -> bool:
    parts = module.split(".")
    path = os.path.join(root, *parts)
    return os.path.isdir(path) or os.path.isfile(path + ".py")


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def _build_graph(filename: str, observations: Dict[str, Any]) -> DiGraph:
    """
    Build a dependency graph from parser observations.

    Single-file variant; the module's own name is used as root.
    """
    graph = DiGraph()
    module_name = os.path.splitext(os.path.basename(filename))[0]

    add_labeled_nodes(graph, observations["modules"], "module")

    for local_name, (module, kind) in observations["bindings"].items():
        graph.add_node(local_name, label=kind)
        graph.add_edge(local_name, module)

    add_labeled_nodes(graph, observations["functions"], "function")
    add_labeled_nodes(graph, observations["classes"], "class")

    for name in sorted(observations["locals"]):
        if name == module_name:
            continue
        if not graph.has_node(name):
            graph.add_node(name, label="local")

    internal_names = (
        observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
    )

    for name in sorted(observations["usages"]):
        if name in internal_names or not is_valid_token(name):
            continue
        elif name in observations["aliases"]:
            add_labeled_nodes(graph, [name], "alias")
        elif name in observations["modules"]:
            add_labeled_nodes(graph, [name], "module")
        elif is_valid_token(name):
            add_labeled_nodes(graph, [name], "usage")

    return graph


# ---------------------------------------------------------------------------
# Observations helpers
# ---------------------------------------------------------------------------

def _empty_observations() -> Dict[str, Any]:
    return {
        "modules": set(),
        "bindings": {},
        "imported_items": set(),
        "aliases": {},
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
    }


def _merge_observations(base: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    base["modules"].update(new["modules"])
    base["bindings"].update(new["bindings"])
    base["imported_items"].update(new["imported_items"])
    base["aliases"].update(new["aliases"])
    base["locals"].update(new["locals"])
    base["functions"].update(new["functions"])
    base["classes"].update(new["classes"])
    base["usages"].update(new["usages"])
    return base


# ---------------------------------------------------------------------------
# Project file iterator
# ---------------------------------------------------------------------------

def _iter_project_files(root: str) -> Tuple[List[str], List[str]]:
    py_files: List[str] = []
    req_files: List[str] = []
    ignore_patterns = _load_gitignore(root)

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in DEFAULT_IGNORED_DIRS and d not in ignore_patterns
        ]
        for f in filenames:
            full = os.path.join(dirpath, f)
            if _should_ignore(full, root, ignore_patterns):
                continue
            if _is_python_file(full):
                py_files.append(full)
            elif _is_requirements_file(full):
                req_files.append(full)

    return py_files, req_files


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_file(filename: str) -> Tuple[DiGraph, Dict[str, Any]]:
    """
    Analyze a single Python or requirements file.

    Args:
        filename: Path to the file.

    Returns:
        ``(dependency_graph, result)`` where *result* contains:
        - ``ghost_dependencies``
        - ``zombie_dependencies``

    Raises:
        ValueError: For unsupported file types.
    """
    if _is_python_file(filename):
        observations = py_extract_tokens(filename)
        graph = _build_graph(filename, observations)
        result: Dict[str, Any] = {
            "ghost_dependencies": usage_ghost.analyze(filename, observations),
            "zombie_dependencies": import_zombie.analyze(observations),
        }
        return graph, result

    if _is_requirements_file(filename):
        observations = req_extract_tokens(filename)
        graph = _build_graph(filename, observations)
        result = {
            "ghost_dependencies": [],
            "zombie_dependencies": [],
        }
        return graph, result

    raise ValueError(f"Unsupported file type: {filename}")


def analyze_project(root: str) -> Tuple[DiGraph, Dict[str, Any]]:
    """
    Analyze an entire project directory.

    Args:
        root: Path to the project root.

    Returns:
        ``(global_graph, result)`` where *result* contains:
        - ``ghost_dependencies``
        - ``zombie_dependencies``
        - ``missing_dependencies``
        - ``unused_dependencies``
    """
    py_files, req_files = _iter_project_files(root)

    global_graph = DiGraph()
    merged_obs = _empty_observations()

    # Collect per-file zombie results independently so that a name used in
    # file A does not hide an unused import of the same name in file B.
    per_file_zombies: Set[str] = set()

    for f in py_files:
        obs = py_extract_tokens(f)
        merged_obs = _merge_observations(merged_obs, obs)
        g = _build_graph(f, obs)
        global_graph = compose(global_graph, g)
        per_file_zombies.update(usage_zombie.analyze(obs))

    req_modules: Set[str] = set()
    for f in req_files:
        obs = req_extract_tokens(f)
        req_modules.update(obs["modules"])

    result: Dict[str, Any] = {
        "ghost_dependencies": import_ghost.analyze(merged_obs),
        "zombie_dependencies": sorted(per_file_zombies),
    }

    used_modules = {
        m for m in merged_obs["modules"]
        if not _is_stdlib(m) and not _is_local_module(m, root)
    }

    result["missing_dependencies"] = sorted(
        m for m in used_modules if m not in req_modules
    )
    result["unused_dependencies"] = sorted(
        m for m in req_modules if m not in used_modules
    )

    return global_graph, result