"""
Lightweight parser for ``pyproject.toml`` dependency sections using pytoml.
"""

from typing import Any, Dict
import pytoml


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


def _extract_version(value: Any) -> str:
    """
    Handles different TOML dependency formats:
    - "requests" = "^2.31"
    - requests = { version = "^2.31", extras = ["security"] }
    - requests = "*"
    """
    if isinstance(value, str):
        return value

    if isinstance(value, dict):
        return value.get("version", "")

    return ""


def parse(filename: str, content: str) -> Dict[str, Any]:
    observations = _empty_observations()

    try:
        data = pytoml.loads(content)
    except Exception:
        return observations  # fail-safe

    dependencies = {}

    # PEP 621 style: [project]
    project = data.get("project", {})
    if "dependencies" in project:
        for dep in project["dependencies"]:
            # e.g. "requests>=2.0"
            name = dep.split()[0].split(">=")[0].split("==")[0]
            dependencies[name] = dep

    # Poetry style: [tool.poetry.dependencies]
    poetry_deps = (
        data.get("tool", {})
        .get("poetry", {})
        .get("dependencies", {})
    )

    dependencies.update(poetry_deps)

    for name, value in dependencies.items():
        norm_name = _normalize_package_name(name)

        if norm_name == "python":
            continue

        version = _extract_version(value)

        observations["modules"].add(norm_name)
        observations["bindings"][norm_name] = (norm_name, "dependency")

        observations["symbols"][norm_name] = {
            "name": norm_name,
            "module": norm_name,
            "kind": "dependency",
            "file": filename,
            "line": None,  # pytoml doesn't preserve line numbers
            "version": version,
        }

    return observations