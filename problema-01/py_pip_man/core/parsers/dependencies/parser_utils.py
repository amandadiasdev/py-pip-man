from typing import Any, Dict


def normalize_package_name(name: str) -> str:
    return name.lower().replace("-", "_")


def empty_observations() -> Dict[str, Any]:
    return {
        "modules": set(),
        "bindings": {},
        "symbols": {},
        "imported_items": set(),
        "aliases": {},
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
    }
