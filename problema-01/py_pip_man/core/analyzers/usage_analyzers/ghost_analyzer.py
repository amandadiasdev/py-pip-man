"""
Usage-level ghost analyzer.

Identifies names that appear in *usages* but are not backed by any import,
local variable, function, or class definition — narrowed to the context of
a specific module name (i.e. the file being analyzed).
"""

import os
from typing import Any, Dict

from py_pip_man.core.parsers.source_code.utils import is_valid_token


def analyze(filename: str, observations: Dict[str, Any]) -> Dict[str, Any]:
    module_name = os.path.splitext(os.path.basename(filename))[0]

    known_names = (
        observations["modules"]
        | set(observations["bindings"].keys())
        | observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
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