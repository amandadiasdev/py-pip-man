import os
import sys
from typing import Any, Dict, Tuple, List, Set
from networkx import DiGraph, compose

from py_pip_man.parsers.py_parser import extract_tokens as py_extract_tokens
from py_pip_man.parsers.req_parser import extract_tokens as req_extract_tokens
from py_pip_man.core.graph_logic import build_graph
from py_pip_man.core.analyzer import find_inconsistences
from py_pip_man.config import DEFAULT_IGNORED_DIRS, DEFAULT_IGNORED_FILES


SUPPORTED_PY = {".py"}
SUPPORTED_REQ = {"requirements.txt", "pyproject.toml"}


def _is_python_file(filename: str) -> bool:
    return os.path.splitext(filename)[1] in SUPPORTED_PY


def _is_requirements_file(filename: str) -> bool:
    return os.path.basename(filename) in SUPPORTED_REQ


def _load_gitignore(root: str) -> Set[str]:
    gitignore_path = os.path.join(root, ".gitignore")
    patterns: Set[str] = set()

    if not os.path.exists(gitignore_path):
        return patterns

    with open(gitignore_path, "r", encoding="utf-8") as f:
        for line in f:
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
        if part in DEFAULT_IGNORED_DIRS:
            return True
        if part in ignore_patterns:
            return True

    basename = os.path.basename(path)

    if basename in DEFAULT_IGNORED_FILES:
        return True
    if basename in ignore_patterns:
        return True

    return False


def _is_stdlib(module: str) -> bool:
    return (
        module in sys.builtin_module_names
        or module in getattr(sys, "stdlib_module_names", set())
    )


def _is_local_module(module: str, root: str) -> bool:
    parts = module.split(".")
    path = os.path.join(root, *parts)

    return (
        os.path.isdir(path)
        or os.path.isfile(path + ".py")
    )


def extract_tokens(filename: str) -> Dict[str, Any]:
    if _is_python_file(filename):
        return py_extract_tokens(filename)

    if _is_requirements_file(filename):
        return req_extract_tokens(filename)

    raise ValueError(f"Unsupported file type: {filename}")


def parse_dependencies(filename: str) -> Tuple[DiGraph, Dict[str, Any]]:
    observations = extract_tokens(filename)
    dependency_graph = build_graph(filename, observations)
    result = find_inconsistences(filename, observations)
    return dependency_graph, result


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


def parse_project(root: str) -> Tuple[DiGraph, Dict[str, Any]]:
    py_files, req_files = _iter_project_files(root)

    global_graph = DiGraph()
    merged_observations = _empty_observations()

    for f in py_files:
        obs = py_extract_tokens(f)
        merged_observations = _merge_observations(merged_observations, obs)

        g = build_graph(f, obs)
        global_graph = compose(global_graph, g)

    req_modules = set()
    for f in req_files:
        obs = req_extract_tokens(f)
        req_modules.update(obs["modules"])

    result = find_inconsistences(root, merged_observations)

    used_modules = {
        m for m in merged_observations["modules"]
        if not _is_stdlib(m)
        and not _is_local_module(m, root)
    }

    missing_dependencies = sorted(
        m for m in used_modules
        if m not in req_modules
    )

    unused_dependencies = sorted(
        m for m in req_modules
        if m not in used_modules
    )

    result["missing_dependencies"] = missing_dependencies
    result["unused_dependencies"] = unused_dependencies

    return global_graph, result