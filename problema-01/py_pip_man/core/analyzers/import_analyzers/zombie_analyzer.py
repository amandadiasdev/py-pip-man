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
        zombie = {m for m in zombie if not _is_local_module(m, root)}
        zombie = {
            m
            for m in zombie
            if not any(
                sym.get("file", "").endswith("__init__.py")
                for sym in symbols.values()
                if sym.get("name") == m or sym.get("module") == m
            )
        }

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
