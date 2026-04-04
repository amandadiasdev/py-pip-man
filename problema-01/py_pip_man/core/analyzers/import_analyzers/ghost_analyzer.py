"""
Ghost-import analyzer.

A *ghost dependency* is a name that appears in the source code (``usages``)
but cannot be resolved through any import, local definition, or built-in.
These are names that *look* like they should be importable but have no
backing import statement.
"""

from typing import Any, Dict

from py_pip_man.core.parsers.source_code.utils import is_valid_token


def analyze(observations: Dict[str, Any]) -> Dict[str, Any]:
    known_names = (
        observations["modules"]
        | set(observations["bindings"].keys())
        | observations["locals"]
        | observations["functions"]
        | observations["classes"]
    )

    symbols = observations.get("symbols", {})

    items = []

    for name in sorted(observations["usages"]):
        if name in known_names or not is_valid_token(name):
            continue

        # ------------------------------------------------------------------
        # Preserve metadata if available
        # ------------------------------------------------------------------
        meta = symbols.get(name, {})

        items.append({
            "name": name,
            "file": meta.get("file"),
            "line": meta.get("line"),
            "version": meta.get("version"),
            "module": meta.get("module"),
            "kind": meta.get("kind", "usage"),
        })

    return {
        "type": "ghost_dependencies",
        "items": items,
    }