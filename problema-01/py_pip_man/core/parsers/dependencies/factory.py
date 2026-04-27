"""
Factory that selects the correct dependency-file parser.

Adding support for a new file format only requires registering it in
``PARSERS`` — callers are unaffected (Open/Closed Principle).
"""

import os
from typing import Any, Dict
from py_pip_man.core.parsers.dependencies import (
    requirements_parser,
    toml_parser,
    lock_parser,
)
from py_pip_man.config import LOCK_FILE_EXTENSION

PARSERS = {
    "requirements.txt": requirements_parser.parse,
    "pyproject.toml": toml_parser.parse,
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

    if parser is None and basename.endswith(LOCK_FILE_EXTENSION):
        parser = lock_parser.parse

    if parser is None:
        raise ValueError(f"Unsupported dependency file: {filename!r}")

    with open(filename, "r", encoding="utf-8") as fh:
        content = fh.read()

    return parser(filename, content)
