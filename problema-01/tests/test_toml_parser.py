"""
Tests for parsers.dependencies.toml_parser.

The toml_parser extracts dependency information from pyproject.toml files.
It supports two declaration styles:

    PEP 621 — dependencies listed under [project].dependencies as strings:
        [project]
        dependencies = ["requests>=2.0", "flask==3.0"]

    Poetry — dependencies declared under [tool.poetry.dependencies] as a
        mapping of name to version constraint (string or dict):
        [tool.poetry.dependencies]
        requests = "^2.31"
        httpx = { version = "^0.27", extras = ["http2"] }

The parse function receives a filename and raw TOML content as a string.
It returns an observations dict with:
    - "modules": set of normalized package names
    - "bindings": {name: (name, "dependency")}
    - "symbols": {name: {name, module, kind, file, line, version}}
    - all other observation keys set to empty collections

Test coverage:
    - Empty content returns empty observations without raising.
    - Invalid TOML returns empty observations (fail-safe).
    - PEP 621: dependencies with >= constraint are parsed correctly.
    - PEP 621: dependencies with == constraint are parsed correctly.
    - PEP 621: dependencies with no constraint are parsed correctly.
    - PEP 621: multiple dependencies are all parsed.
    - Poetry: string version constraint is stored verbatim.
    - Poetry: dict version constraint extracts the "version" key.
    - Poetry: dict with no "version" key stores empty string.
    - Poetry: "python" entry is skipped.
    - Both styles: names are normalized (lowercase, hyphens → underscores).
    - Both styles: line is always None.
    - Both styles: file is stored as provided.
    - Both styles: kind is always "dependency".
    - Both styles: symbol structure contains all expected keys.
    - Both styles present together: both are merged into observations.
"""

import pytoml
import pytest

from py_pip_man.core.parsers.dependencies.toml_parser import parse

FILENAME = "/project/pyproject.toml"



def _pep621_content(*deps: str) -> str:
    data = {"project": {"dependencies": list(deps)}}
    return pytoml.dumps(data)


def _poetry_content(**deps) -> str:
    data = {"tool": {"poetry": {"dependencies": dict(deps)}}}
    return pytoml.dumps(data)



def test_empty_content_returns_empty_observations():
    result = parse(FILENAME, "")

    assert result["modules"] == set()
    assert result["bindings"] == {}
    assert result["symbols"] == {}


def test_invalid_toml_returns_empty_observations():
    result = parse(FILENAME, "this is not toml ][[[")

    assert result["modules"] == set()
    assert result["symbols"] == {}


def test_no_dependency_sections_returns_empty_observations():
    content = pytoml.dumps({"build-system": {"requires": ["hatchling"]}})
    result = parse(FILENAME, content)

    assert result["modules"] == set()


def test_pep621_dependency_with_gte_constraint():
    result = parse(FILENAME, _pep621_content("requests>=2.0"))

    assert "requests" in result["modules"]


def test_pep621_dependency_with_eq_constraint():
    result = parse(FILENAME, _pep621_content("flask==3.0"))

    assert "flask" in result["modules"]


def test_pep621_dependency_with_no_constraint():
    result = parse(FILENAME, _pep621_content("click"))

    assert "click" in result["modules"]


def test_pep621_multiple_dependencies_all_parsed():
    result = parse(FILENAME, _pep621_content("requests>=2.0", "flask==3.0", "click"))

    assert {"requests", "flask", "click"}.issubset(result["modules"])


def test_pep621_version_stored_as_full_string():
    result = parse(FILENAME, _pep621_content("requests>=2.0"))

    assert result["symbols"]["requests"]["version"] == "requests>=2.0"



def test_poetry_string_version_is_stored():
    result = parse(FILENAME, _poetry_content(requests="^2.31"))

    assert result["symbols"]["requests"]["version"] == "^2.31"


def test_poetry_dict_version_is_extracted():
    content = pytoml.dumps(
        {
            "tool": {
                "poetry": {
                    "dependencies": {"httpx": {"version": "^0.27", "extras": ["http2"]}}
                }
            }
        }
    )
    result = parse(FILENAME, content)

    assert result["symbols"]["httpx"]["version"] == "^0.27"


def test_poetry_dict_without_version_key_stores_empty_string():
    content = pytoml.dumps(
        {"tool": {"poetry": {"dependencies": {"httpx": {"extras": ["http2"]}}}}}
    )
    result = parse(FILENAME, content)

    assert result["symbols"]["httpx"]["version"] == ""


def test_poetry_python_entry_is_skipped():
    result = parse(FILENAME, _poetry_content(python="^3.10", requests="^2.31"))

    assert "python" not in result["modules"]
    assert "requests" in result["modules"]



def test_hyphenated_name_normalized_to_underscores():
    result = parse(FILENAME, _poetry_content(**{"some-package": "^1.0"}))

    assert "some_package" in result["modules"]
    assert "some-package" not in result["modules"]


def test_uppercase_name_normalized_to_lowercase():
    result = parse(FILENAME, _poetry_content(**{"Requests": "^2.31"}))

    assert "requests" in result["modules"]
    assert "Requests" not in result["modules"]
    

def test_symbol_has_correct_structure():
    result = parse(FILENAME, _poetry_content(flask="^3.0"))

    sym = result["symbols"]["flask"]
    assert sym["name"] == "flask"
    assert sym["module"] == "flask"
    assert sym["kind"] == "dependency"
    assert sym["file"] == FILENAME
    assert sym["line"] is None
    assert sym["version"] == "^3.0"


def test_line_is_always_none():
    result = parse(FILENAME, _poetry_content(click="^8.0"))

    assert result["symbols"]["click"]["line"] is None


def test_file_stored_as_provided():
    result = parse(FILENAME, _poetry_content(click="^8.0"))

    assert result["symbols"]["click"]["file"] == FILENAME


def test_binding_kind_is_dependency():
    result = parse(FILENAME, _poetry_content(flask="^3.0"))

    assert result["bindings"]["flask"] == ("flask", "dependency")



def test_pep621_and_poetry_styles_merged():
    content = pytoml.dumps(
        {
            "project": {"dependencies": ["requests>=2.0"]},
            "tool": {"poetry": {"dependencies": {"flask": "^3.0"}}},
        }
    )
    result = parse(FILENAME, content)

    assert "requests" in result["modules"]
    assert "flask" in result["modules"]
