"""
Lightweight parser for ``pyproject.toml`` dependency sections.
"""

import re
from typing import Any, Dict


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


def parse(filename: str, content: str) -> Dict[str, Any]:
    observations = _empty_observations()
    in_poetry = False

    for lineno, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()

        if stripped == "[tool.poetry.dependencies]":
            in_poetry = True
            continue

        if stripped.startswith("[") and stripped.endswith("]"):
            in_poetry = False
            continue

        if not in_poetry or "=" not in stripped:
            continue

        name, rhs = stripped.split("=", 1)
        name = _normalize_package_name(name.strip())

        if name == "python":
            continue

        version = rhs.strip().strip('"').strip("'")

        observations["modules"].add(name)
        observations["bindings"][name] = (name, "dependency")

        observations["symbols"][name] = {
            "name": name,
            "module": name,
            "kind": "dependency",
            "file": filename,
            "line": lineno,
            "version": version,
        }

    return observations