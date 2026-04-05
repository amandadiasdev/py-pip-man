"""
Parser for ``requirements.txt`` files.
"""

import re
from typing import Any, Dict


def _normalize_package_name(name: str) -> str:
    return name.lower().replace("-", "_")


def _empty_observations() -> Dict[str, Any]:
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


def _extract_version(line: str) -> str | None:
    match = re.search(r"([><=~!]=?.*)", line)
    if match:
        return match.group(1).lstrip("><~!=").strip()
    return None


def parse(filename: str, content: str) -> Dict[str, Any]:
    observations = _empty_observations()

    for lineno, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.strip()

        if not line or line.startswith("#"):
            continue

        line = line.split("#", 1)[0].strip()
        line = line.split(";", 1)[0].strip()

        match = re.match(r"^[a-zA-Z0-9_\-\.]+", line)
        if not match:
            continue

        name = _normalize_package_name(match.group(0))
        version = _extract_version(line)

        observations["modules"].add(name)
        observations["bindings"][name] = (name, "dependency")

        observations["symbols"][name] = {
            "name": name,
            "module": name,
            "kind": "dependency",
            "file": filename,
            "line": lineno,
            "version": version,
        }

    return observations
