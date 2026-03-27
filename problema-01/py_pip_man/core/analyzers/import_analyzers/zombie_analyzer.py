"""
Zombie-import analyzer.

A *zombie dependency* is an import that exists in the source file but is
never referenced anywhere in the code.  These dead imports add noise and
may hide stale requirements.
"""

from typing import Any, Dict, List, Set


def analyze(observations: Dict[str, Any]) -> List[str]:
    """
    Return imports that are never used.

    Args:
        observations: Collected observations from the parser.

    Returns:
        Sorted list of zombie dependency names.
    """
    # Build the set of *resolved* usages — if an alias or a binding's local
    # name is used, its backing module counts as used too.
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

    return sorted(zombie)
