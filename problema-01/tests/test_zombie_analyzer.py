"""
Tests for import_analyzers.zombie_analyzer.

A zombie dependency is an import that exists in the source file but is never
referenced anywhere in the code. These dead imports add noise and may indicate
stale requirements.

The analyze function receives an observations dict (produced by the source-code
parser) and returns a dict with two keys:
    - "type": always "zombie_dependencies"
    - "items": list of dicts, one per zombie name found

Detection logic (in order):
    1. Build resolved_usage from usages.
    2. For each alias, if the alias itself is used, mark its backing module as
       resolved (e.g. "import pandas as pd" — if "pd" is used, "pandas" is resolved).
    3. For each binding, if any local name bound to a module is used, mark that
       module as resolved (e.g. "from requests import get" — if "get" is used,
       "requests" is resolved).
    4. Any module in observations["modules"] that is not in resolved_usage is a zombie.
    5. For alias bindings: if the alias itself is unused, the backing module is a zombie.
    6. For imported_item bindings: if the local name is unused, the local name is a zombie.

Test coverage:
    - No imports produces no zombies.
    - Imported module that is directly used is not a zombie.
    - Imported module that is never used is a zombie.
    - Alias used resolves the backing module (not a zombie).
    - Alias unused marks the backing module as a zombie.
    - Imported item (from x import y) used is not a zombie.
    - Imported item unused is a zombie (flagged by local name, not module).
    - Module resolved indirectly via a used binding is not a zombie.
    - Multiple zombies are all returned.
    - Metadata from symbols is preserved in the output item.
    - Fallback metadata resolution via symbol's "module" field.
    - Item without any symbol metadata has None metadata fields.
    - Output is sorted alphabetically by name.
"""

from py_pip_man.core.analyzers.import_analyzers.zombie_analyzer import analyze


def _base_observations(**overrides):
    obs = {
        "modules": set(),
        "bindings": {},
        "symbols": {},
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
        "imported_items": set(),
        "aliases": {},
    }
    obs.update(overrides)
    return obs


def test_no_imports_returns_empty():
    obs = _base_observations()
    result = analyze(obs)

    assert result["type"] == "zombie_dependencies"
    assert result["items"] == []


def test_used_module_is_not_zombie():
    obs = _base_observations(
        modules={"requests"},
        usages={"requests"},
    )
    result = analyze(obs)

    assert result["items"] == []


def test_unused_module_is_zombie():
    obs = _base_observations(modules={"requests"})
    result = analyze(obs)

    assert len(result["items"]) == 1
    assert result["items"][0]["name"] == "requests"


def test_used_alias_resolves_backing_module():
    obs = _base_observations(
        modules={"pandas"},
        aliases={"pd": "pandas"},
        bindings={"pd": ("pandas", "alias")},
        usages={"pd"},
    )
    result = analyze(obs)

    assert result["items"] == []


def test_unused_alias_flags_backing_module_as_zombie():
    obs = _base_observations(
        modules={"pandas"},
        aliases={"pd": "pandas"},
        bindings={"pd": ("pandas", "alias")},
    )
    result = analyze(obs)

    names = {item["name"] for item in result["items"]}
    assert "pandas" in names


def test_used_imported_item_is_not_zombie():
    obs = _base_observations(
        modules={"requests"},
        bindings={"get": ("requests", "imported_item")},
        imported_items={"get"},
        usages={"get"},
    )
    result = analyze(obs)

    assert result["items"] == []


def test_unused_imported_item_is_zombie():
    obs = _base_observations(
        modules={"requests"},
        bindings={"get": ("requests", "imported_item")},
        imported_items={"get"},
    )
    result = analyze(obs)

    names = {item["name"] for item in result["items"]}
    assert "get" in names


def test_module_resolved_via_used_binding():
    obs = _base_observations(
        modules={"requests"},
        bindings={
            "get": ("requests", "imported_item"),
            "post": ("requests", "imported_item"),
        },
        imported_items={"get", "post"},
        usages={"get"},
    )
    result = analyze(obs)

    names = {item["name"] for item in result["items"]}
    assert "requests" not in names
    assert "post" in names


def test_multiple_unused_modules_all_flagged():
    obs = _base_observations(modules={"requests", "flask", "numpy"})
    result = analyze(obs)

    names = {item["name"] for item in result["items"]}
    assert names == {"requests", "flask", "numpy"}


def test_mixed_used_and_unused_modules():
    obs = _base_observations(
        modules={"requests", "flask"},
        usages={"requests"},
    )
    result = analyze(obs)

    names = {item["name"] for item in result["items"]}
    assert names == {"flask"}


def test_zombie_carries_metadata_from_symbols():
    obs = _base_observations(
        modules={"requests"},
        symbols={
            "requests": {
                "file": "/project/main.py",
                "line": 3,
                "version": "2.31.0",
                "module": "requests",
                "kind": "dependency",
            }
        },
    )
    result = analyze(obs)

    assert len(result["items"]) == 1
    item = result["items"][0]
    assert item["file"] == "/project/main.py"
    assert item["line"] == 3
    assert item["version"] == "2.31.0"
    assert item["kind"] == "dependency"


def test_zombie_fallback_metadata_via_module_field():
    obs = _base_observations(
        modules={"requests"},
        symbols={
            "req": {
                "file": "/project/main.py",
                "line": 1,
                "version": None,
                "module": "requests",
                "kind": "alias",
            }
        },
    )
    result = analyze(obs)

    assert len(result["items"]) == 1
    item = result["items"][0]
    assert item["file"] == "/project/main.py"
    assert item["module"] == "requests"


def test_zombie_without_symbol_has_none_metadata():
    obs = _base_observations(modules={"flask"})
    result = analyze(obs)

    item = result["items"][0]
    assert item["file"] is None
    assert item["line"] is None
    assert item["version"] is None
    assert item["module"] is None
    assert item["kind"] == "import"


def test_items_are_sorted_alphabetically():
    obs = _base_observations(modules={"numpy", "flask", "requests"})
    result = analyze(obs)

    names = [item["name"] for item in result["items"]]
    assert names == sorted(names)
