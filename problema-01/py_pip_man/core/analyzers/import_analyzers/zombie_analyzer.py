"""
Zombie-import analyzer.

A *zombie dependency* is an import that exists in the source file but is
never referenced anywhere in the code. These dead imports add noise and
may hide stale requirements.
"""

import os
from typing import Any, Dict, Set
import sys as stdlib_sys


def _is_local_module(module: str, root: str) -> bool:
    parts = module.split(".")
    path = os.path.join(root, *parts)
    if os.path.isdir(path) or os.path.isfile(path + ".py"):
        return True
    name = parts[-1]
    for dirpath, dirnames, filenames in os.walk(root):
        if name + ".py" in filenames or name in dirnames:
            return True
    return False


def analyze(observations: Dict[str, Any], root: str = "") -> Dict[str, Any]:
    resolved_usage: Set[str] = set(observations["usages"])

    for alias, module in observations["aliases"].items():
        if alias in observations["usages"]:
            resolved_usage.add(module)
            resolved_usage.add(alias)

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
            if (
                local_name not in observations["usages"]
                and local_name not in resolved_usage
                and module not in resolved_usage
            ):
                zombie.add(module)
        elif kind == "imported_item":
            if (
                local_name not in observations["usages"]
                and local_name not in observations["functions"]
                and local_name not in observations["classes"]
            ):
                zombie.add(local_name)

    stdlib = set(stdlib_sys.builtin_module_names) | getattr(
        stdlib_sys, "stdlib_module_names", set()
    )
    zombie = {m for m in zombie if m not in stdlib}

    symbols = observations.get("symbols", {})

    if root:
        # Build a mapping: local_name -> origin module (for imported_items)
        imported_item_origin: Dict[str, str] = {
            local_name: module
            for local_name, (module, kind) in observations["bindings"].items()
            if kind == "imported_item"
        }

        def _is_local(name: str) -> bool:
            if _is_local_module(name, root):
                return True
            origin = imported_item_origin.get(name)
            if origin and _is_local_module(origin, root):
                return True
            return False

        zombie = {m for m in zombie if not _is_local(m)}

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
