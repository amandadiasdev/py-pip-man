"""
Tests for package_analyzers.outdated_analyzer.

The outdated_analyzer compares declared dependency versions against the latest
versions available on PyPI and returns a status entry for each dependency.

It calls get_latest_version (from api_wrapper) for each dependency. Since that
function makes HTTP requests, all tests mock it to avoid network calls and to
control exactly what PyPI "returns" in each scenario.

The analyze function receives a list of dicts with the structure:
    [{"name": "<package>", "version": "<installed_version>"}, ...]

It returns a list of dicts with the status of each dependency:
    [
        {
            "name": ...,
            "installed_version": ...,
            "latest_version": ...,
            "status": "outdated" | "up_to_date",
        },
        ...
    ]

Test coverage:
    - Empty input produces empty output.
    - Up-to-date packages are returned with status "up_to_date".
    - Outdated packages are returned with status "outdated".
    - Output dicts contain exactly the expected keys (including "status").
    - Mixed input returns one entry per package with the correct status.
    - All outdated packages are returned with status "outdated".
    - Package where get_latest_version returns empty string is omitted.
    - Package where version is None is still compared (treated as outdated).
    - Package where name is None does not raise.
    - Missing name/version keys do not raise.
"""

from unittest.mock import patch

from py_pip_man.core.analyzers.package_analyzers.outdated_analyzer import analyze

MOCK_TARGET = (
    "py_pip_man.core.analyzers.package_analyzers.outdated_analyzer.get_latest_version"
)
MOCK_METRICS_TARGET = "py_pip_man.core.analyzers.package_analyzers.outdated_analyzer.get_dependency_metrics"


def test_empty_input_returns_empty_list():
    """No dependencies produces no results."""
    result = analyze([])

    assert result == []


def test_up_to_date_package_is_flagged_as_up_to_date():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests", "version": "2.31.0"}])

    assert len(result) == 1
    assert result[0]["status"] == "up_to_date"
    assert result[0]["name"] == "requests"
    assert result[0]["installed_version"] == "2.31.0"
    assert result[0]["latest_version"] == "2.31.0"


def test_outdated_package_is_flagged_as_outdated():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests", "version": "2.28.0"}])

    assert len(result) == 1
    assert result[0]["status"] == "outdated"
    assert result[0]["name"] == "requests"
    assert result[0]["installed_version"] == "2.28.0"
    assert result[0]["latest_version"] == "2.31.0"


def test_output_dict_has_correct_keys():
    with patch(MOCK_TARGET, return_value="3.0.0"), patch(
        MOCK_METRICS_TARGET, return_value={"age_days": 5}
    ):
        result = analyze([{"name": "flask", "version": "2.0.0"}])

    assert set(result[0].keys()) == {
        "name",
        "installed_version",
        "latest_version",
        "status",
        "latest_age_days",
    }


def test_returns_both_outdated_and_up_to_date_packages():
    def fake_latest(name):
        return {"requests": "2.31.0", "click": "8.1.7"}[name]

    deps = [
        {"name": "requests", "version": "2.28.0"},  # outdated
        {"name": "click", "version": "8.1.7"},  # up to date
    ]

    with patch(MOCK_TARGET, side_effect=fake_latest):
        result = analyze(deps)

    by_name = {item["name"]: item for item in result}

    assert len(result) == 2
    assert by_name["requests"]["status"] == "outdated"
    assert by_name["click"]["status"] == "up_to_date"


def test_all_outdated_packages_are_returned():
    def fake_latest(name):
        return {"requests": "2.31.0", "flask": "3.0.0"}[name]

    deps = [
        {"name": "requests", "version": "2.28.0"},
        {"name": "flask", "version": "2.0.0"},
    ]

    with patch(MOCK_TARGET, side_effect=fake_latest):
        result = analyze(deps)

    statuses = {item["name"]: item["status"] for item in result}

    assert statuses == {"requests": "outdated", "flask": "outdated"}


def test_package_with_empty_latest_is_omitted():
    """Packages whose latest version cannot be retrieved are skipped entirely."""
    with patch(MOCK_TARGET, return_value=""):
        result = analyze([{"name": "unknown-pkg", "version": "1.0.0"}])

    assert result == []


def test_package_with_none_version_is_compared():
    with patch(MOCK_TARGET, return_value="2.31.0"):
        result = analyze([{"name": "requests", "version": None}])

    assert len(result) == 1
    assert result[0]["installed_version"] is None
    assert result[0]["status"] == "outdated"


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
    assert result[0]["status"] == "outdated"
