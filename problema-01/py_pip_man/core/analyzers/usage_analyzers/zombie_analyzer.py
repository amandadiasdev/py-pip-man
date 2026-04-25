"""
Usage-level zombie analyzer.

Same logic as the import-level zombie analyzer but operates on the merged
observations of an entire project, where the "root" path replaces the
single filename.
"""

import sys as stdlib_sys
from typing import Any, Dict, Set


def analyze(observations: Dict[str, Any]) -> Dict[str, Any]:
    resolved_usage: Set[str] = set(observations["usages"])

    for alias, module in observations["aliases"].items():
        if alias in observations["usages"]:
            resolved_usage.add(module)

    module_usage_map: Dict[str, Set[str]] = {}
    for local_name, (module, _kind) in observations["bindings"].items():
        module_usage_map.setdefault(module, set()).add(local_name)

    for module, local_names in module_usage_map.items():
        if local_names & observations["usages"]:
            resolved_usage.add(module)

    zombie: Set[str] = set()

    for module in observations["modules"]:
        if module not in resolved_usage:
            zombie.add(module)

    for local_name, (module, kind) in observations["bindings"].items():
        if kind == "alias":
            if local_name not in observations["usages"]:
                zombie.add(module)
        elif kind == "imported_item":
            if local_name not in observations["usages"]:
                zombie.add(local_name)

    stdlib = set(stdlib_sys.builtin_module_names) | getattr(
        stdlib_sys, "stdlib_module_names", set()
    )
    zombie = {m for m in zombie if m not in stdlib}
    symbols = observations.get("symbols", {})

    items = []

    for name in sorted(zombie):
        meta = symbols.get(name, {})
        if not meta:
            for sym in symbols.values():
                if sym.get("module") == name:
                    meta = sym
                    break

        items.append(
            {
                "name": name,
                "file": meta.get("file"),
                "line": meta.get("line"),
                "version": meta.get("version"),
                "module": meta.get("module"),
                "kind": meta.get("kind", "import"),
            }
        )

    return {
        "type": "zombie_dependencies",
        "items": items,
    }
