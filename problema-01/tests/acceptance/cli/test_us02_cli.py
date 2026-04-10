import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli


def test_developer_can_ignore_configured_directories(tmp_path: Path):
    """
    US02 - As a developer, I want the tool to ignore configured files and
    directories (e.g., tests/, docs/), to focus on analyzing the main code.
    """
    requirements_file = tmp_path / "requirements.txt"
    requirements_file.write_text("requests==2.33.1\n", encoding="utf-8")

    gitignore_file = tmp_path / ".gitignore"
    gitignore_file.write_text("tests/\n", encoding="utf-8")

    src_dir = tmp_path / "src"
    src_dir.mkdir()
    main_file = src_dir / "main.py"
    main_file.write_text(
        "import requests\n" "requests.get('https://example.com')\n", encoding="utf-8"
    )

    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    test_file = tests_dir / "test_main.py"
    test_file.write_text(
        "import pytest\n" "import boto3\n" "pytest.main()\n" "boto3.client('s3')\n",
        encoding="utf-8",
    )

    result = run_cli(["check", str(tmp_path)])
    output = result["stdout"].lower()

    assert result["returncode"] == 0
    assert "• requests" in output
    assert "• pytest" not in output
    assert "• boto3" not in output
