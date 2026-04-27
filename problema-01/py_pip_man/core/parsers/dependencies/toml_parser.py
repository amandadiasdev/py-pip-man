"""
Lightweight parser for ``pyproject.toml`` dependency sections using pytoml.
"""

import tomllib
from typing import Any, Dict
from .parser_utils import normalize_package_name, empty_observations
import re

_PEP621_DEP_PATTERN = re.compile(r"^([a-zA-Z0-9_\-\.]+)\s*(.*)$")
_VERSION_OPERATORS = "><~!=^"


def _extract_version(value: Any) -> str:
    """
    Extract a clean version number from a dependency value.

    Handles two input shapes:
        - str specifier (e.g. ">=2.0", "^1.5", "==3.0") → strips operators.
        - dict with "version" key (Poetry table form) → extracts and cleans.

    Args:
        value: Specifier string or Poetry-style dict.

    Returns:
        Cleaned version number (e.g. "2.0"), or empty string when absent.
    """
    raw = ""

    if isinstance(value, str):
        raw = value
    elif isinstance(value, dict):
        raw = value.get("version", "")

    cleaned = raw.strip().lstrip(_VERSION_OPERATORS).strip()
    return cleaned


def parse(filename: str, content: str) -> Dict[str, Any]:
    observations = empty_observations()

    try:
        data = tomllib.loads(content)
    except Exception:
        return observations

    dependencies = {}

    project = data.get("project", {})
    if "dependencies" in project:
        for dep in project["dependencies"]:
            match = _PEP621_DEP_PATTERN.match(dep.strip())
            if not match:
                continue
            dep_name = match.group(1)
            dep_spec = match.group(2).strip()
            dependencies[dep_name] = dep_spec

    poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})

    dependencies.update(poetry_deps)

    for name, value in dependencies.items():
        norm_name = normalize_package_name(name)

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
            "line": None,
            "version": version,
        }

    return observations
