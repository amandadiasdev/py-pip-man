"""
Tests for usage_analyzers.ghost_analyzer.

A ghost dependency is a name that appears in the source code (usages)
but cannot be resolved through any import, local definition, built-in,
or the module's own name — it looks like an external dependency that was
never declared or imported.

The analyze function receives a filename (used to derive the module name)
and an observations dict (produced by the source-code parser). It returns
a dict with two keys:
    - "type": always "ghost_dependencies"
    - "items": list of dicts, one per ghost name found

Test coverage:
    - No usages produces no ghosts.
    - Usages backed by modules, bindings, locals, functions, classes,
      or the module's own name are NOT flagged.
    - Usages with no backing are flagged as ghosts.
    - Invalid tokens (single chars, dunders, builtins) are filtered out.
    - Metadata from the symbols dict is preserved in the output item.
    - When no symbol metadata exists, all metadata fields are None.
    - Mixed scenarios where some usages are backed and others are not.
"""

from py_pip_man.core.analyzers.usage_analyzers.ghost_analyzer import analyze


def _base_observations(**overrides):
    """Return a minimal observations dict with optional field overrides."""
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


FILENAME = "/project/my_module.py"


def test_no_usages_returns_empty():
    obs = _base_observations()
    result = analyze(FILENAME, obs)

    assert result["type"] == "ghost_dependencies"
    assert result["items"] == []


def test_usage_backed_by_module_is_not_ghost():
    obs = _base_observations(
        modules={"requests"},
        usages={"requests"},
    )
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_usage_backed_by_binding_is_not_ghost():
    obs = _base_observations(
        bindings={"pd": ("pandas", "alias")},
        usages={"pd"},
    )
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_usage_backed_by_local_is_not_ghost():
    obs = _base_observations(
        locals={"my_var"},
        usages={"my_var"},
    )
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_usage_backed_by_function_is_not_ghost():
    obs = _base_observations(
        functions={"helper"},
        usages={"helper"},
    )
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_usage_backed_by_class_is_not_ghost():
    obs = _base_observations(
        classes={"MyClass"},
        usages={"MyClass"},
    )
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_usage_matching_module_name_is_not_ghost():
    # "my_module" is derived from the filename — must not be flagged.
    obs = _base_observations(usages={"my_module"})
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_unbacked_usage_is_ghost():
    obs = _base_observations(usages={"numpy"})
    result = analyze(FILENAME, obs)

    assert len(result["items"]) == 1
    assert result["items"][0]["name"] == "numpy"
    assert result["items"][0]["kind"] == "usage"


def test_multiple_unbacked_usages_all_flagged():
    obs = _base_observations(usages={"numpy", "flask", "boto3"})
    result = analyze(FILENAME, obs)

    names = {item["name"] for item in result["items"]}
    assert names == {"numpy", "flask", "boto3"}


def test_single_char_usage_is_filtered():
    obs = _base_observations(usages={"x"})
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_dunder_usage_is_filtered():
    obs = _base_observations(usages={"__name__"})
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_builtin_usage_is_filtered():
    obs = _base_observations(usages={"len", "print", "range"})
    result = analyze(FILENAME, obs)

    assert result["items"] == []


def test_ghost_carries_metadata_from_symbols():
    obs = _base_observations(
        usages={"numpy"},
        symbols={
            "numpy": {
                "file": "/project/my_module.py",
                "line": 5,
                "version": "1.24.0",
                "module": "numpy",
                "kind": "dependency",
            }
        },
    )
    result = analyze(FILENAME, obs)

    assert len(result["items"]) == 1
    item = result["items"][0]
    assert item["file"] == "/project/my_module.py"
    assert item["line"] == 5
    assert item["version"] == "1.24.0"
    assert item["kind"] == "dependency"


def test_ghost_without_symbol_has_none_metadata():
    obs = _base_observations(usages={"flask"})
    result = analyze(FILENAME, obs)

    item = result["items"][0]
    assert item["file"] is None
    assert item["line"] is None
    assert item["version"] is None
    assert item["module"] is None


def test_mixed_backed_and_unbacked_usages():
    obs = _base_observations(
        modules={"os"},
        bindings={"pd": ("pandas", "alias")},
        locals={"counter"},
        usages={"os", "pd", "counter", "flask", "boto3"},
    )
    result = analyze(FILENAME, obs)

    names = {item["name"] for item in result["items"]}
    assert names == {"flask", "boto3"}
