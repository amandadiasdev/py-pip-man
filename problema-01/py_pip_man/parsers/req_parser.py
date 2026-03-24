import re
from typing import Any, Dict, Set


def _base_observations() -> Dict[str, Any]:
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


def _normalize_package_name(name: str) -> str:
    """
    Normalize package name to match import-style naming when possible.
    Example: scikit-learn -> sklearn
    """
    return name.lower().replace("-", "_")


def _parse_requirements_txt(content: str) -> Set[str]:
    packages: Set[str] = set()

    for line in content.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        # Remove inline comments
        line = line.split("#")[0].strip()

        # Remove environment markers (; python_version...)
        line = line.split(";")[0].strip()

        # Extract package name (before version specifiers)
        match = re.match(r"^[a-zA-Z0-9_\-\.]+", line)
        if match:
            pkg = _normalize_package_name(match.group(0))
            packages.add(pkg)

    return packages


def _parse_pyproject_toml(content: str) -> Set[str]:
    """
    Very lightweight parser for dependencies in pyproject.toml.
    Supports:
      - [project].dependencies
      - [tool.poetry.dependencies]
    """
    packages: Set[str] = set()

    in_dependencies_block = False

    for line in content.splitlines():
        stripped = line.strip()

        # Detect dependency sections
        if stripped in (
            "[project]",
            "[tool.poetry.dependencies]",
        ):
            in_dependencies_block = True
            continue

        if stripped.startswith("[") and stripped.endswith("]"):
            in_dependencies_block = False
            continue

        if not in_dependencies_block:
            continue

        if not stripped or stripped.startswith("#"):
            continue

        # project.dependencies = [ ... ]
        if "dependencies" in stripped and "=" in stripped:
            # skip declaration line itself
            continue

        # poetry style: package = "^1.0"
        if "=" in stripped:
            name = stripped.split("=")[0].strip()
            pkg = _normalize_package_name(name)
            packages.add(pkg)
            continue

        # array style: "fastapi>=0.1",
        match = re.search(r'"([^"]+)"', stripped)
        if match:
            raw = match.group(1)
            pkg_match = re.match(r"^[a-zA-Z0-9_\-\.]+", raw)
            if pkg_match:
                pkg = _normalize_package_name(pkg_match.group(0))
                packages.add(pkg)

    return packages


def extract_tokens(filename: str) -> Dict[str, Any]:
    """
    Parse dependency files (requirements.txt or pyproject.toml)
    and return observations compatible with the analyzer.

    Args:
        filename (str): Path to file.

    Returns:
        Dict[str, Any]: Observations.
    """
    observations = _base_observations()

    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()

    if filename.endswith("requirements.txt"):
        packages = _parse_requirements_txt(content)

    elif filename.endswith("pyproject.toml"):
        packages = _parse_pyproject_toml(content)

    else:
        raise ValueError(f"Unsupported requirements file: {filename}")

    # Treat packages as "modules" for compatibility with analyzer
    observations["modules"].update(packages)

    return observations