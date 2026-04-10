import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli


def test_analyze_command_on_single_python_file(tmp_path: Path):
    """
    Tests the 'analyze' command on a single Python source file.

    Verifies that the command correctly identifies file-scoped ghost and
    zombie dependencies without needing a full project context, and ensures
    it exits with a success code (0) unlike the 'check' command.
    """
    script_file = tmp_path / "script.py"
    script_file.write_text(
        "import numpy\n" "requests.get('https://api.github.com')\n", encoding="utf-8"
    )

    result = run_cli(["analyze", str(script_file)])
    output = result["stdout"].lower()

    assert result["returncode"] == 0

    assert "zombie dependencies" in output
    assert "• numpy" in output

    assert "ghost dependencies" in output
    assert "• requests" in output


def test_analyze_command_on_single_requirements_file(tmp_path: Path):
    """
    Tests the 'analyze' command on a single requirements file.

    Verifies that the command parses the declared dependencies, connects
    to the PyPI API to check their status, and formats the output properly.
    """
    req_file = tmp_path / "requirements.txt"
    req_file.write_text("requests==2.33.1\n", encoding="utf-8")

    result = run_cli(["analyze", str(req_file)])
    output = result["stdout"].lower()

    assert result["returncode"] == 0

    assert "declared dependencies" in output
    assert "• requests" in output

    assert "status dependencies" in output
    assert "latest:" in output
