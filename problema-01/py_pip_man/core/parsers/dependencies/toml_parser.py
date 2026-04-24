"""
Lightweight parser for ``pyproject.toml`` dependency sections using pytoml.
"""

import tomllib
from typing import Any, Dict
from .parser_utils import normalize_package_name, empty_observations

def _extract_version(value: Any) -> str:
    raw = ""

    if isinstance(value, str):
        raw = value
    elif isinstance(value, dict):
        raw = value.get("version", "")

    return raw.strip()


def parse(filename: str, content: str) -> Dict[str, Any]:
    observations = empty_observations()

    try:
        data = tomllib.loads(content)
    except Exception:
        return observations 

    dependencies = {}

    project = data.get("project", {})
    if "dependencies" in project:
        for dep in project["dependencies"]:
            name = dep.split()[0].split(">=")[0].split("==")[0]
            dependencies[name] = dep

    poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})

    dependencies.update(poetry_deps)

    for name, value in dependencies.items():
        norm_name = normalize_package_name(name)

        if norm_name == "python":
            continue

        version = _extract_version(value)

        observations["modules"].add(norm_name)
        observations["bindings"][norm_name] = (norm_name, "dependency")

        observations["symbols"][norm_name] = {
            "name": norm_name,
            "module": norm_name,
            "kind": "dependency",
            "file": filename,
            "line": None, 
            "version": version,
        }

    return observations
