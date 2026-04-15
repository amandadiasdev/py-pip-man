import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli, FIXTURE_DIR, DECLARED


def test_developer_can_check_outdated_dependencies():
    """
    US05 - As a developer, I want the tool to query an external data
    source (i.e., PyPI) to check if the dependencies used in the project
    are outdated, to evaluate the need for updates.

    This test uses the existing FakeProject fixture to verify that the tool
    successfully contacts the PyPI API, retrieves the latest versions for
    the declared dependencies, and formats the output with the installed
    and latest versions.
    """
    result = run_cli(["check", str(FIXTURE_DIR)])
    output = result["stdout"].lower()

    assert result["returncode"] == 1
    assert "status dependencies" in output

    for dep in DECLARED:
        assert f"• {dep}" in output

    assert "installed:" in output
    assert "latest:" in output
    assert "status:" in output
