"""
Parser for ``requirements.txt`` files.
"""

import re
from typing import Set


def _normalize_package_name(name: str) -> str:
    """Normalize a package name to import-style (e.g. ``scikit-learn`` → ``sklearn``)."""
    return name.lower().replace("-", "_")


def parse(content: str) -> Set[str]:
    """
    Extract package names from the content of a ``requirements.txt`` file.

    Args:
        content: Raw file text.

    Returns:
        Set of normalized package names.
    """
    packages: Set[str] = set()

    for line in content.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        # Remove inline comments and environment markers.
        line = line.split("#")[0].strip()
        line = line.split(";")[0].strip()

        match = re.match(r"^[a-zA-Z0-9_\-\.]+", line)
        if match:
            packages.add(_normalize_package_name(match.group(0)))

    return packages
