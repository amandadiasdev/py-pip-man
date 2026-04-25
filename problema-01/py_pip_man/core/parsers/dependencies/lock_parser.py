"""
Parser for ``uv.lock`` and ``poetry.lock`` files.
"""

import os
import tomllib
from typing import Any, Dict, Set
from .parser_utils import normalize_package_name, empty_observations


def _extract_version(pkg: Dict[str, Any]) -> str | None:
    """
    Reads the version field from a package entry.

    Returns None if the field is missing or empty.
    """
    version = pkg.get("version", "").strip()
    return version or None


def _extract_uv_direct_dependencies(packages: list) -> Set[str]:
    """
    Locate the editable (project root) package in a uv.lock and return
    the set of normalized names listed under its ``dependencies``.

    Returns an empty set when no editable package is found, signaling
    that direct/transitive distinction is unavailable.
    """
    direct_names: Set[str] = set()

    for pkg in packages:
        if "editable" not in pkg.get("source", {}):
            continue

        for dep in pkg.get("dependencies", []):
            dep_name = normalize_package_name(dep.get("name", "").strip())
            if dep_name:
                direct_names.add(dep_name)
        break  # only one editable root expected

    return direct_names


def parse(filename: str, content: str) -> Dict[str, Any]:
    """
    Reads a ``uv.lock`` or ``poetry.lock`` file and returns the list of dependencies.

    Each symbol carries an ``is_direct`` flag:
    - For uv.lock with a detected editable root, packages listed in the root's
      ``dependencies`` are marked True; others (transitives) are marked False.
    - When no editable root is found (or for poetry.lock), ``is_direct`` is None,
      meaning the distinction could not be determined.
    """
    observations = empty_observations()

    try:
        data = tomllib.loads(content)
    except Exception:
        return observations  # fail-safe

    basename = os.path.basename(filename)
    is_uv = basename == "uv.lock" or "requires-python" in data

    packages = data.get("package", [])

    direct_names: Set[str] = set()
    if is_uv:
        direct_names = _extract_uv_direct_dependencies(packages)

    can_classify = bool(direct_names)

    for pkg in packages:
        # uv marks the project itself as editable — skip it
        if is_uv and "editable" in pkg.get("source", {}):
            continue

        # poetry separates main and dev packages — keep main only
        if not is_uv and pkg.get("category", "main") == "dev":
            continue

        name = normalize_package_name(pkg.get("name", "").strip())
        if not name:
            continue

        is_direct = name in direct_names if can_classify else None

        observations["modules"].add(name)
        observations["bindings"][name] = (name, "dependency")

        observations["symbols"][name] = {
            "name": name,
            "module": name,
            "kind": "dependency",
            "file": filename,
            "line": None,
            "version": _extract_version(pkg),
            "is_direct": is_direct,
        }

    return observations
