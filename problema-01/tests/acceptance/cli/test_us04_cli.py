import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli


def test_developer_can_identify_ghost_dependencies(tmp_path: Path):
    """
    US04 - As a developer, I want the tool to identify imports used in the
    code but not declared as dependencies, to avoid failures in other
    environments (ghost dependencies).

    This test verifies that if a module is imported and used in the Python
    files, but is absent from the configuration files (e.g., requirements.txt),
    it is correctly flagged as a 'ghost dependency'.
    """
    req_file = tmp_path / "requirements.txt"
    req_file.write_text("requests==2.33.1\n", encoding="utf-8")

    src_dir = tmp_path / "src"
    src_dir.mkdir()
    main_file = src_dir / "main.py"

    main_file.write_text(
        "import requests\n"
        "import boto3\n"
        "\n"
        "requests.get('https://example.com')\n"
        "client = boto3.client('s3')\n",
        encoding="utf-8",
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert result["returncode"] == 1

    assert "ghost dependencies" in output
    assert "• boto3" in output

    assert (
        "• requests"
        not in output.split("ghost dependencies")[1].split("────────────────")[0]
    )
