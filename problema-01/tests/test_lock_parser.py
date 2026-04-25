"""
Tests for parsers.dependencies.lock_parser.

The lock_parser handles two lock file formats: uv.lock and poetry.lock.
Both store packages in [[package]] blocks but use different conventions:
    - uv.lock: project root is marked with source.editable — must be skipped.
      Format is detected by filename ("uv.lock") or by the presence of a
      top-level "requires-python" key.
    - poetry.lock: packages have a "category" field — only "main" are kept,
      "dev" packages are excluded.

The parse function receives a filename and the raw file content as a string.
It returns an observations dict with:
    - "modules": set of normalized package names
    - "bindings": {name: (name, "dependency")}
    - "symbols": {name: {name, module, kind, file, line, version}}
    - all other observation keys set to empty collections

Test coverage:
    - Empty content returns empty observations without raising.
    - Invalid TOML returns empty observations (fail-safe).
    - uv.lock: regular packages are parsed correctly.
    - uv.lock: editable (project root) entries are skipped.
    - uv.lock: version is extracted and stored in symbols.
    - uv.lock: packages with missing version store None.
    - uv.lock: package names are normalized (lowercased, hyphens → underscores).
    - uv.lock: detected via top-level "requires-python" key regardless of filename.
    - poetry.lock: main packages are parsed correctly.
    - poetry.lock: dev packages are excluded.
    - poetry.lock: packages with no category field default to "main" and are kept.
    - Both formats: line is always None (lock files have no line numbers).
    - Both formats: file path is stored as provided.
"""

import pytoml

from py_pip_man.core.parsers.dependencies.lock_parser import parse


def _uv_content(*packages: dict) -> str:
    """
    Build a minimal uv.lock TOML string containing the given package dicts.
    Includes the top-level requires-python key so format detection works
    regardless of the filename passed.
    """
    data = {"requires-python": ">=3.10", "package": list(packages)}
    return pytoml.dumps(data)


def _poetry_content(*packages: dict) -> str:
    """
    Build a minimal poetry.lock TOML string containing the given package dicts.
    Does NOT include requires-python so it is treated as poetry format.
    """
    data = {"package": list(packages)}
    return pytoml.dumps(data)


UV_FILE = "/project/uv.lock"
POETRY_FILE = "/project/poetry.lock"


def test_empty_content_returns_empty_observations():
    result = parse(UV_FILE, "")

    assert result["modules"] == set()
    assert result["bindings"] == {}
    assert result["symbols"] == {}


def test_invalid_toml_returns_empty_observations():
    result = parse(UV_FILE, "this is not toml ][[[")

    assert result["modules"] == set()
    assert result["symbols"] == {}


def test_no_packages_key_returns_empty_observations():
    content = pytoml.dumps({"requires-python": ">=3.10"})
    result = parse(UV_FILE, content)

    assert result["modules"] == set()


def test_uv_regular_package_is_parsed():
    pkg = {"name": "requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert "requests" in result["modules"]
    assert "requests" in result["symbols"]


def test_uv_package_binding_is_dependency():
    pkg = {"name": "flask", "version": "3.0.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert result["bindings"]["flask"] == ("flask", "dependency")


def test_uv_package_version_is_stored():
    pkg = {"name": "click", "version": "8.1.7"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert result["symbols"]["click"]["version"] == "8.1.7"


def test_uv_package_missing_version_stores_none():
    pkg = {"name": "click"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert result["symbols"]["click"]["version"] is None


def test_uv_editable_package_is_skipped():
    editable = {"name": "my_project", "version": "0.1.0", "source": {"editable": "."}}
    regular = {"name": "requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(editable, regular))

    assert "my_project" not in result["modules"]
    assert "requests" in result["modules"]


def test_uv_name_normalized_hyphens_to_underscores():
    pkg = {"name": "some-package", "version": "1.0.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert "some_package" in result["modules"]
    assert "some-package" not in result["modules"]


def test_uv_name_normalized_to_lowercase():
    pkg = {"name": "Requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert "requests" in result["modules"]
    assert "Requests" not in result["modules"]


def test_uv_detected_by_requires_python_key():
    pkg = {"name": "requests", "version": "2.31.0", "source": {"editable": "."}}
    content = _uv_content(pkg)  # includes requires-python
    result = parse("/project/custom.lock", content)

    assert "requests" not in result["modules"]


def test_uv_symbol_has_correct_structure():
    pkg = {"name": "httpx", "version": "0.27.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    sym = result["symbols"]["httpx"]
    assert sym["name"] == "httpx"
    assert sym["module"] == "httpx"
    assert sym["kind"] == "dependency"
    assert sym["file"] == UV_FILE
    assert sym["line"] is None
    assert sym["version"] == "0.27.0"
    assert sym["is_direct"] is None  # no editable root in this fixture


def test_poetry_main_package_is_parsed():
    pkg = {"name": "flask", "version": "3.0.0", "category": "main"}
    result = parse(POETRY_FILE, _poetry_content(pkg))

    assert "flask" in result["modules"]


def test_poetry_dev_package_is_excluded():
    pkg = {"name": "pytest", "version": "8.0.0", "category": "dev"}
    result = parse(POETRY_FILE, _poetry_content(pkg))

    assert "pytest" not in result["modules"]


def test_poetry_package_without_category_defaults_to_main():
    pkg = {"name": "click", "version": "8.1.7"}
    result = parse(POETRY_FILE, _poetry_content(pkg))

    assert "click" in result["modules"]


def test_poetry_mixed_main_and_dev():
    main_pkg = {"name": "requests", "version": "2.31.0", "category": "main"}
    dev_pkg = {"name": "black", "version": "24.0.0", "category": "dev"}
    result = parse(POETRY_FILE, _poetry_content(main_pkg, dev_pkg))

    assert "requests" in result["modules"]
    assert "black" not in result["modules"]


def test_line_is_always_none_uv():
    pkg = {"name": "requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert result["symbols"]["requests"]["line"] is None


def test_line_is_always_none_poetry():
    pkg = {"name": "requests", "version": "2.31.0", "category": "main"}
    result = parse(POETRY_FILE, _poetry_content(pkg))

    assert result["symbols"]["requests"]["line"] is None


def test_file_path_is_stored_as_provided():
    pkg = {"name": "requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert result["symbols"]["requests"]["file"] == UV_FILE


def test_uv_marks_direct_dependencies_as_true():
    """Packages listed in the editable root's dependencies are marked direct."""
    editable = {
        "name": "my_project",
        "version": "0.1.0",
        "source": {"editable": "."},
        "dependencies": [{"name": "requests"}],
    }
    direct = {"name": "requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(editable, direct))

    assert result["symbols"]["requests"]["is_direct"] is True


def test_uv_marks_transitive_dependencies_as_false():
    """Packages not in the root's dependencies are marked transitive."""
    editable = {
        "name": "my_project",
        "version": "0.1.0",
        "source": {"editable": "."},
        "dependencies": [{"name": "requests"}],
    }
    direct = {"name": "requests", "version": "2.31.0"}
    transitive = {"name": "urllib3", "version": "2.0.0"}
    result = parse(UV_FILE, _uv_content(editable, direct, transitive))

    assert result["symbols"]["urllib3"]["is_direct"] is False


def test_uv_marks_is_direct_as_none_when_no_editable_root():
    """Without an editable root, classification is unavailable."""
    pkg = {"name": "requests", "version": "2.31.0"}
    result = parse(UV_FILE, _uv_content(pkg))

    assert result["symbols"]["requests"]["is_direct"] is None


def test_uv_direct_dependency_name_is_normalized():
    """Hyphenated dep names in root list match normalized package names."""
    editable = {
        "name": "my_project",
        "source": {"editable": "."},
        "dependencies": [{"name": "prompt-toolkit"}],
    }
    direct = {"name": "prompt-toolkit", "version": "3.0.0"}
    result = parse(UV_FILE, _uv_content(editable, direct))

    assert result["symbols"]["prompt_toolkit"]["is_direct"] is True


def test_poetry_marks_is_direct_as_none():
    """Poetry locks don't support direct/transitive classification yet."""
    pkg = {"name": "requests", "version": "2.31.0", "category": "main"}
    result = parse(POETRY_FILE, _poetry_content(pkg))

    assert result["symbols"]["requests"]["is_direct"] is None
