"""
Lightweight parser for ``pyproject.toml`` dependency sections.

Supports:
- ``[project].dependencies``
- ``[tool.poetry.dependencies]``
"""

import re
from typing import Set


def _normalize_package_name(name: str) -> str:
    return name.lower().replace("-", "_")


def parse(content: str) -> Set[str]:
    """
    Extract package names from the content of a ``pyproject.toml`` file.

    Args:
        content: Raw file text.

    Returns:
        Set of normalized package names.
    """
    packages: Set[str] = set()
    in_dependencies_block = False

    for line in content.splitlines():
        stripped = line.strip()

        if stripped in ("[project]", "[tool.poetry.dependencies]"):
            in_dependencies_block = True
            continue

        if stripped.startswith("[") and stripped.endswith("]"):
            in_dependencies_block = False
            continue

        if not in_dependencies_block or not stripped or stripped.startswith("#"):
            continue

        # Skip the ``dependencies = [...]`` declaration line itself.
        if "dependencies" in stripped and "=" in stripped:
            continue

        # Poetry style: ``package = "^1.0"``
        if "=" in stripped:
            name = stripped.split("=")[0].strip()
            packages.add(_normalize_package_name(name))
            continue

        # Array style: ``"fastapi>=0.1",``
        match = re.search(r'"([^"]+)"', stripped)
        if match:
            raw = match.group(1)
            pkg_match = re.match(r"^[a-zA-Z0-9_\-\.]+", raw)
            if pkg_match:
                packages.add(_normalize_package_name(pkg_match.group(0)))

    return packages
