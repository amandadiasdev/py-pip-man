"""
Ghost-import analyzer.

A *ghost dependency* is a name that appears in the source code (``usages``)
but cannot be resolved through any import, local definition, or built-in.
These are names that *look* like they should be importable but have no
backing import statement.
"""

from typing import Any, Dict, List

from py_pip_man.core.parsers.source_code.utils import is_valid_token


def analyze(observations: Dict[str, Any]) -> List[str]:
    """
    Return names that are used but have no known origin.

    Args:
        observations: Collected observations from the parser.

    Returns:
        Sorted list of ghost dependency names.
    """
    known_names = (
        observations["modules"]
        | set(observations["bindings"].keys())
        | observations["locals"]
        | observations["functions"]
        | observations["classes"]
    )

    return sorted(
        name
        for name in observations["usages"]
        if name not in known_names and is_valid_token(name)
    )
