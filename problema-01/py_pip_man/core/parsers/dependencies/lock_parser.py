"""
Parser for ``uv.lock`` and ``poetry.lock`` files.
"""

import os
from typing import Any, Dict

import tomllib

def _normalize_package_name(name: str) -> str:
    return name.lower().replace("-", "_")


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


def _extract_version(pkg: Dict[str, Any]) -> str | None:
    """
    Reads the version field from a package entry.

    Returns None if the field is missing or empty.
    """
    version = pkg.get("version", "").strip()
    return version or None


def parse(filename: str, content: str) -> Dict[str, Any]:
    """
    Reads a ``uv.lock`` or ``poetry.lock`` file and returns the list of dependencies.

    The format is detected automatically from the filename. Both formats store
    packages in ``[[package]]`` blocks, but with different fields:
    - ``uv.lock`` marks the project itself with ``editable`` — those are skipped.
    - ``poetry.lock`` separates packages by category — only ``main`` are kept.
    """
    observations = _empty_observations()

    try:
        data = tomllib.loads(content)
    except Exception:
        return observations  # fail-safe

    # uv.lock has a top-level "requires-python" key; poetry.lock does not
    basename = os.path.basename(filename)
    is_uv = basename == "uv.lock" or "requires-python" in data

    for pkg in data.get("package", []):
        # uv marks the project itself as editable — skip it
        if is_uv and "editable" in pkg.get("source", {}):
            continue

        # poetry separates main and dev packages — keep main only
        if not is_uv and pkg.get("category", "main") == "dev":
            continue

        name = _normalize_package_name(pkg.get("name", "").strip())
        if not name:
            continue

        observations["modules"].add(name)
        observations["bindings"][name] = (name, "dependency")

        observations["symbols"][name] = {
            "name": name,
            "module": name,
            "kind": "dependency",
            "file": filename,
            "line": None,  # lock files do not preserve line numbers
            "version": _extract_version(pkg),
        }

    return observations
