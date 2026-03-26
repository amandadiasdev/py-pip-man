"""
Factory that selects the correct dependency-file parser.

Adding support for a new file format only requires registering it in
``PARSERS`` — callers are unaffected (Open/Closed Principle).
"""

import os
from typing import Any, Dict, Set

from py_pip_man.core.parsers.dependencies import requirements_parser, lock_parser


def _empty_observations() -> Dict[str, Any]:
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


# Maps basename → parse function (str → Set[str])
PARSERS = {
    "requirements.txt": requirements_parser.parse,
    "pyproject.toml": lock_parser.parse,
}


def extract_tokens(filename: str) -> Dict[str, Any]:
    """
    Parse a dependency file and return observations compatible with the
    analyzer interface.

    Args:
        filename: Path to ``requirements.txt`` or ``pyproject.toml``.

    Returns:
        Observations dict with ``modules`` populated.

    Raises:
        ValueError: When the file type is not supported.
    """
    basename = os.path.basename(filename)
    parser = PARSERS.get(basename)

    if parser is None:
        raise ValueError(f"Unsupported dependency file: {filename}")

    with open(filename, "r", encoding="utf-8") as fh:
        content = fh.read()

    packages: Set[str] = parser(content)
    observations = _empty_observations()
    observations["modules"].update(packages)
    return observations
