import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli, DECLARED, GHOST, UNUSED, FIXTURE_DIR


def test_developer_can_select_project_by_directory():
    """
    US01 - As a developer, I want to select a Python project by pointing
    to its directory so the tool analyzes its dependencies and imports.

    This test verifies that pointing to a directory correctly triggers
    both dependency parsing (finding declared packages) and source code
    parsing (finding ghost, zombie, and unused imports).
    """
    result = run_cli(["check", str(FIXTURE_DIR)])
    output = result["stdout"].lower()

    assert result["returncode"] == 1

    assert "checking project:" in output
    assert str(FIXTURE_DIR).lower() in output

    assert "declared dependencies" in output
    for dep in DECLARED:
        assert f"• {dep}" in output

    assert "ghost dependencies" in output
    for ghost in GHOST:
        assert f"• {ghost}" in output

    assert "unused dependencies" in output
    for unused in UNUSED:
        assert f"• {unused}" in output
