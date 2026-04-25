"""
Analysis coordinator.
"""

import os
import sys
from networkx import DiGraph, compose
from typing import Any, Dict, List, Set, Tuple, Optional
from py_pip_man.config import (
    DEFAULT_IGNORED_DIRS,
    DEFAULT_IGNORED_FILES,
    SUPPORTED_PY_EXTENSIONS,
    SUPPORTED_REQ_FILES,
    PACKAGE_IMPORT_ALIASES,
    LOCK_FILE_EXTENSION,
)
from py_pip_man.core.parsers.source_code.py_parser import (
    extract_tokens as py_extract_tokens,
)
from py_pip_man.core.parsers.dependencies.factory import (
    extract_tokens as req_extract_tokens,
)
from py_pip_man.core.parsers.source_code.utils import (
    is_valid_token,
    add_labeled_nodes,
)
from py_pip_man.core.analyzers.import_analyzers import ghost_analyzer as import_ghost
from py_pip_man.core.analyzers.import_analyzers import zombie_analyzer as import_zombie
from py_pip_man.core.analyzers.usage_analyzers import ghost_analyzer as usage_ghost
from py_pip_man.core.analyzers.usage_analyzers import zombie_analyzer as usage_zombie
from py_pip_man.core.analyzers.package_analyzers import outdated_analyzer
from py_pip_man.core.api_wrapper import get_dependency_metrics

_ENRICHABLE_CATEGORIES = {
    "total_dependencies",
    "unused_dependencies",
    "outdated_dependencies",
    "ghost_dependencies",
    "zombie_dependencies",
    "missing_dependencies",
}


def _empty_observations() -> Dict[str, Any]:
    return {
        "modules": set(),
        "bindings": {},
        "symbols": {},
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
    base["symbols"].update(new.get("symbols", {}))
    base["imported_items"].update(new["imported_items"])
    base["aliases"].update(new["aliases"])
    base["locals"].update(new["locals"])
    base["functions"].update(new["functions"])
    base["classes"].update(new["classes"])
    base["usages"].update(new["usages"])
    return base


def _normalize_result(result: Any, kind: str) -> Dict[str, Any]:
    """
    Ensure analyzer output follows standard schema:
    {
        "type": "...",
        "items": [...]
    }
    """
    if isinstance(result, dict) and "items" in result:
        return result

    return {
        "type": f"{kind}_dependencies",
        "items": [
            {
                "name": name,
                "file": None,
                "line": None,
                "version": None,
                "kind": kind,
            }
            for name in result
        ],
    }


def _is_python_file(filename: str) -> bool:
    return os.path.splitext(filename)[1] in SUPPORTED_PY_EXTENSIONS


def _is_requirements_file(filename: str) -> bool:
    return os.path.basename(filename) in SUPPORTED_REQ_FILES


def _is_lock_file(filename: str) -> bool:
    return filename.endswith(LOCK_FILE_EXTENSION)


def _normalize_path(path: str) -> str:
    return path.replace("\\", "/").strip().rstrip("/")


def _load_gitignore(root: str) -> Set[str]:
    path = os.path.join(root, ".gitignore")
    patterns: Set[str] = set()

    if not os.path.exists(path):
        return patterns

    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            if line.endswith("/"):
                line = line[:-1]

            patterns.add(_normalize_path(line))

    return patterns


def _matches_user_ignored_path(rel_path: str, ignored_paths: Set[str]) -> bool:
    """
    Checks whether a relative path matches a user-defined ignored path.
    Examples:
    - ignored_paths = {"tests", "docs", "src/legacy"}
    - matches:
        tests
        tests/unit/test_x.py
        docs/readme.md
        src/legacy/module.py
    """
    rel_path = _normalize_path(rel_path)

    for ignored in ignored_paths:
        ignored = _normalize_path(ignored)

        if not ignored:
            continue

        if rel_path == ignored or rel_path.startswith(ignored + "/"):
            return True

    return False


def _should_ignore(
    path: str,
    root: str,
    ignore_patterns: Set[str],
    ignored_paths: Optional[Set[str]] = None,
) -> bool:
    ignored_paths = ignored_paths or set()

    rel = os.path.relpath(path, root)
    rel = _normalize_path(rel)

    parts = rel.split("/")

    for part in parts:
        if part in DEFAULT_IGNORED_DIRS:
            return True

    basename = os.path.basename(path)

    if basename in DEFAULT_IGNORED_FILES:
        return True

    if _matches_user_ignored_path(rel, ignore_patterns):
        return True

    if _matches_user_ignored_path(rel, ignored_paths):
        return True

    return False


def _iter_project_files(
    root: str,
    ignored_paths: Optional[Set[str]] = None,
) -> Tuple[List[str], List[str]]:
    py_files: List[str] = []
    req_files: List[str] = []
    ignore_patterns = _load_gitignore(root)
    ignored_paths = ignored_paths or set()

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d
            for d in dirnames
            if not _should_ignore(
                os.path.join(dirpath, d),
                root,
                ignore_patterns,
                ignored_paths,
            )
        ]

        for f in filenames:
            full = os.path.join(dirpath, f)

            if _should_ignore(full, root, ignore_patterns, ignored_paths):
                continue

            if _is_python_file(full):
                py_files.append(full)
            elif _is_requirements_file(full):
                req_files.append(full)

    return py_files, req_files


def _is_stdlib(module: str) -> bool:
    return module in sys.builtin_module_names or module in getattr(
        sys, "stdlib_module_names", set()
    )


def _is_local_module(module: str, root: str) -> bool:
    parts = module.split(".")

    path = os.path.join(root, *parts)
    if os.path.isdir(path) or os.path.isfile(path + ".py"):
        return True

    root_basename = os.path.basename(root.rstrip("/\\"))
    if parts[0] == root_basename:
        path_without_root_name = os.path.join(root, *parts[1:])
        if os.path.isdir(path_without_root_name) or os.path.isfile(
            path_without_root_name + ".py"
        ):
            return True

    return False


def _find_project_root(start_path: str) -> str:
    """
    Walks up from start_path looking for a project root marker file.

    Args:
        start_path: directory to start the upward search.

    Returns:
        Path to the nearest ancestor containing a project marker.
        Falls back to start_path if no marker is found.
    """
    markers = ("pyproject.toml", "setup.py", ".git")
    current = os.path.abspath(start_path)

    while True:
        for marker in markers:
            if os.path.exists(os.path.join(current, marker)):
                found_root = current
                return found_root

        parent = os.path.dirname(current)
        if parent == current:
            fallback = start_path
            return fallback
        current = parent


def _build_graph(filename: str, observations: Dict[str, Any]) -> DiGraph:
    graph = DiGraph()
    module_name = os.path.splitext(os.path.basename(filename))[0]

    add_labeled_nodes(graph, observations["modules"], "module")

    for local_name, (module, kind) in observations["bindings"].items():
        graph.add_node(local_name, label=kind)
        graph.add_edge(local_name, module)

    add_labeled_nodes(graph, observations["functions"], "function")
    add_labeled_nodes(graph, observations["classes"], "class")

    for name in observations["locals"]:
        if name != module_name and not graph.has_node(name):
            graph.add_node(name, label="local")

    internal = (
        observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
    )

    for name in observations["usages"]:
        if name in internal or not is_valid_token(name):
            continue

        if name in observations["aliases"]:
            add_labeled_nodes(graph, [name], "alias")
        elif name in observations["modules"]:
            add_labeled_nodes(graph, [name], "module")
        else:
            add_labeled_nodes(graph, [name], "usage")

    return graph


def analyze_file(filename: str) -> Tuple[DiGraph, Dict[str, Any]]:
    if _is_python_file(filename):
        observations = py_extract_tokens(filename)
        graph = _build_graph(filename, observations)

        result = {
            "ghost_dependencies": _normalize_result(
                usage_ghost.analyze(filename, observations),
                "ghost",
            ),
            "zombie_dependencies": _normalize_result(
                import_zombie.analyze(
                    observations,
                    root=_find_project_root(os.path.dirname(filename)),
                ),
                "zombie",
            ),
        }
        return graph, enrich_with_metrics(result)

    if _is_requirements_file(filename) or _is_lock_file(filename):
        observations = req_extract_tokens(filename)
        graph = _build_graph(filename, observations)

        result = {
            "total_dependencies": {
                "type": "total_dependencies",
                "items": list(observations.get("symbols", {}).values()),
            },
            "outdated_dependencies": {
                "type": "outdated_dependencies",
                "items": outdated_analyzer.analyze(
                    [
                        {
                            "name": sym.get("name"),
                            "version": sym.get("version"),
                        }
                        for sym in observations.get("symbols", {}).values()
                    ]
                ),
            },
        }
        return graph, enrich_with_metrics(result)

    raise ValueError(f"Unsupported file: {filename}")


def _resolve_import_name(declared_name: str) -> str:
    """
    Translate a declared package name into its import name.
    Example: 'pillow' -> 'pil' (because users write `from PIL import ...`).
    """
    return PACKAGE_IMPORT_ALIASES.get(declared_name, declared_name)


def analyze_project(
    root: str,
    ignored_paths: Optional[List[str]] = None,
) -> Tuple[DiGraph, Dict[str, Any]]:
    """
    Analyze a whole project, allowing user-configured ignored paths.

    Parameters
    ----------
    root : str
        Project root directory.
    ignored_paths : list[str] | None
        Relative paths or folder names to ignore, e.g.:
        ["tests", "docs", ".venv", "src/legacy"]
    """
    ignored_paths_set: Set[str] = {
        _normalize_path(path) for path in (ignored_paths or []) if str(path).strip()
    }

    py_files, req_files = _iter_project_files(root, ignored_paths_set)

    global_graph = DiGraph()
    merged_obs = _empty_observations()

    for f in py_files:
        obs = py_extract_tokens(f)
        merged_obs = _merge_observations(merged_obs, obs)

        g = _build_graph(f, obs)
        global_graph = compose(global_graph, g)

    req_modules: Set[str] = set()
    declared_symbols: Dict[str, Any] = {}

    priority = {
        "pyproject.toml": 0,
        "requirements.txt": 1,
        "poetry.lock": 2,
        "uv.lock": 3,
    }

    sorted_req_files = sorted(
        req_files,
        key=lambda f: priority.get(os.path.basename(f), 99),
    )

    for f in sorted_req_files:
        obs = req_extract_tokens(f)
        req_modules.update(obs["modules"])
        declared_symbols.update(obs.get("symbols", {}))

    used_modules = {
        m.lower()
        for m in merged_obs["modules"]
        if not _is_stdlib(m) and not _is_local_module(m, root)
    }
    declared_import_names = {_resolve_import_name(name) for name in declared_symbols}

    result: Dict[str, Any] = {
        "ghost_dependencies": _normalize_result(
            import_ghost.analyze(merged_obs),
            "ghost",
        ),
        "zombie_dependencies": _normalize_result(
            import_zombie.analyze(merged_obs, root=root),
            "zombie",
        ),
        "total_dependencies": {
            "type": "total_dependencies",
            "items": list(declared_symbols.values()),
        },
        "missing_dependencies": {
            "type": "missing_dependencies",
            "items": [
                {
                    "name": m,
                    "file": None,
                    "line": None,
                    "version": None,
                    "kind": "module",
                }
                for m in sorted(used_modules - declared_import_names)
            ],
        },
        "unused_dependencies": {
            "type": "unused_dependencies",
            "items": [
                declared_symbols[name]
                for name in declared_symbols
                if _resolve_import_name(name) not in used_modules
            ],
        },
        "outdated_dependencies": {
            "type": "outdated_dependencies",
            "items": outdated_analyzer.analyze(
                [
                    {
                        "name": sym.get("name"),
                        "version": sym.get("version"),
                    }
                    for sym in declared_symbols.values()
                ]
            ),
        },
        "analyzed_files": {
            "type": "analyzed_files",
            "items": sorted(py_files + req_files),
        },
        "ignored_paths": {
            "type": "ignored_paths",
            "items": sorted(ignored_paths_set),
        },
    }

    result = enrich_with_metrics(result)
    return global_graph, result


def enrich_with_metrics(result: dict) -> dict:
    for category_key, category in result.items():
        if category_key not in _ENRICHABLE_CATEGORIES:
            continue

        items = category.get("items", [])

        for item in items:
            if not isinstance(item, dict):
                continue

            name = item.get("name")
            version = item.get("version")

            if not name:
                continue

            metrics = get_dependency_metrics(name, version)
            item.update(metrics)

    return result
