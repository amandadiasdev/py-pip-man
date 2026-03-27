"""
Usage-level ghost analyzer.

Identifies names that appear in *usages* but are not backed by any import,
local variable, function, or class definition — narrowed to the context of
a specific module name (i.e. the file being analyzed).
"""

import os
from typing import Any, Dict, List

from py_pip_man.core.parsers.source_code.utils import is_valid_token


def analyze(filename: str, observations: Dict[str, Any]) -> List[str]:
    """
    Return usage-level ghost dependencies for a specific file.

    The module's own name is added to the known-names set so self-references
    are never flagged.

    Args:
        filename: Path to the analyzed source file.
        observations: Collected observations from the parser.

    Returns:
        Sorted list of ghost dependency names.
    """
    module_name = os.path.splitext(os.path.basename(filename))[0]

    known_names = (
        observations["modules"]
        | set(observations["bindings"].keys())
        | observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
    )

    return sorted(
        name
        for name in observations["usages"]
        if name not in known_names and is_valid_token(name)
    )
