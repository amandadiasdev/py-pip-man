"""
Outdated-package analyzer.

Compares declared requirements against installed versions and flags packages
that have a newer release available on PyPI.

This module intentionally has **no hard dependency** on ``pip`` internals —
it shells out to ``pip index versions`` so it works in any Python environment.
"""

import subprocess
import sys
from typing import Dict, List, Optional, Tuple


def _get_installed_packages() -> Dict[str, str]:
    """
    Return a mapping of {package_name: installed_version} for all packages
    visible to the current interpreter.
    """
    result = subprocess.run(
        [sys.executable, "-m", "pip", "list", "--format=freeze"],
        capture_output=True,
        text=True,
    )
    packages: Dict[str, str] = {}
    for line in result.stdout.splitlines():
        if "==" in line:
            name, version = line.split("==", 1)
            packages[name.lower()] = version.strip()
    return packages


def _get_latest_version(package: str) -> Optional[str]:
    """
    Query PyPI for the latest available version of *package*.

    Returns ``None`` when the query fails or the package is not found.
    """
    result = subprocess.run(
        [sys.executable, "-m", "pip", "index", "versions", package],
        capture_output=True,
        text=True,
    )
    # Output example: "package (x.y.z)"
    for line in result.stdout.splitlines():
        if "LATEST" in line.upper() or "Available versions" in line:
            continue
        if package.lower() in line.lower() and "(" in line:
            try:
                latest = line.split("(")[1].split(")")[0].strip()
                return latest
            except IndexError:
                pass
    return None


def analyze(required_modules: List[str]) -> List[Dict[str, str]]:
    """
    Check which of the *required_modules* are outdated.

    Args:
        required_modules: List of package names declared in requirements.

    Returns:
        List of dicts with keys ``package``, ``installed``, ``latest``
        for each outdated package.
    """
    installed = _get_installed_packages()
    outdated: List[Dict[str, str]] = []

    for module in required_modules:
        key = module.lower()
        current = installed.get(key)
        if current is None:
            continue  # not installed — skip (missing_dependencies handles this)

        latest = _get_latest_version(module)
        if latest and latest != current:
            outdated.append(
                {"package": module, "installed": current, "latest": latest}
            )

    return outdated
