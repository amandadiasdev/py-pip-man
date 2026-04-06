"""
Tests for package_analyzers.outdated_analyzer.

The outdated_analyzer compares declared dependency versions against the latest
versions available on PyPI and flags packages where a newer release exists.

It calls get_latest_version (from api_wrapper) for each dependency. Since that
function makes HTTP requests, all tests mock it to avoid network calls and to
control exactly what PyPI "returns" in each scenario.

The analyze function receives a list of dicts with the structure:
    [{"name": "<package>", "version": "<installed_version>"}, ...]

It returns a list of dicts for each outdated package:
    [{"name": ..., "installed_version": ..., "latest_version": ...}, ...]

Test coverage:
    - Empty input produces empty output.
    - Package with no newer version is not flagged.
    - Package with a newer version is flagged with correct fields.
    - Multiple packages: only outdated ones are returned.
    - Package where get_latest_version returns empty string is not flagged.
    - Package where version is None (undeclared) is still compared correctly.
    - Package where name is None does not raise.
    - All packages outdated: all are returned.
    - Output dict contains exactly the expected keys and values.
"""

from unittest.mock import patch

from py_pip_man.core.analyzers.package_analyzers.outdated_analyzer import analyze

MOCK_TARGET = (
    "py_pip_man.core.analyzers.package_analyzers.outdated_analyzer.get_latest_version"
)


def test_empty_input_returns_empty_list():
    """No dependencies produces no outdated results."""
    result = analyze([])

    assert result == []



def test_up_to_date_package_is_not_flagged():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests", "version": "2.31.0"}])

    assert result == []


def test_outdated_package_is_flagged():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests", "version": "2.28.0"}])

    assert len(result) == 1
    assert result[0]["name"] == "requests"
    assert result[0]["installed_version"] == "2.28.0"
    assert result[0]["latest_version"] == "2.31.0"


def test_outdated_package_output_has_correct_keys():
    with patch(MOCK_TARGET, return_value="3.0.0"):
        result = analyze([{"name": "flask", "version": "2.0.0"}])

    assert set(result[0].keys()) == {"name", "installed_version", "latest_version"}



def test_only_outdated_packages_are_returned():

    def fake_latest(name):
        return {"requests": "2.31.0", "click": "8.1.7"}[name]

    deps = [
        {"name": "requests", "version": "2.28.0"},  # outdated
        {"name": "click", "version": "8.1.7"},  # up to date
    ]

    with patch(MOCK_TARGET, side_effect=fake_latest):
        result = analyze(deps)

    assert len(result) == 1
    assert result[0]["name"] == "requests"


def test_all_outdated_packages_are_returned():
    def fake_latest(name):
        return {"requests": "2.31.0", "flask": "3.0.0"}[name]

    deps = [
        {"name": "requests", "version": "2.28.0"},
        {"name": "flask", "version": "2.0.0"},
    ]

    with patch(MOCK_TARGET, side_effect=fake_latest):
        result = analyze(deps)

    names = {item["name"] for item in result}
    assert names == {"requests", "flask"}



def test_package_with_empty_latest_is_not_flagged():
    with patch(MOCK_TARGET, return_value=""):
        result = analyze([{"name": "unknown-pkg", "version": "1.0.0"}])

    assert result == []
    

def test_package_with_none_version_is_compared():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests", "version": None}])

    assert len(result) == 1
    assert result[0]["installed_version"] is None


def test_package_with_none_name_does_not_raise():
    with patch(MOCK_TARGET, return_value=""):
        result = analyze([{"name": None, "version": "1.0.0"}])

    assert result == []


def test_package_missing_name_key_does_not_raise():
    with patch(MOCK_TARGET, return_value=""):
        result = analyze([{"version": "1.0.0"}])

    assert result == []


def test_package_missing_version_key_does_not_raise():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests"}])

    assert len(result) == 1
    assert result[0]["installed_version"] is None
