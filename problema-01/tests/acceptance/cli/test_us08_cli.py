"""
Acceptance tests for the `analyze` command (single file analysis).

Complements US03–US07 tests (which use `check` on a full project)
by validating the same behaviors on individual files via `analyze`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli, FIXTURE_DIR, DECLARED


def test_analyze_can_identify_zombie_dependencies(tmp_path: Path):
    """
    US03 (analyze) - As a developer, I want the tool to cross-reference
    imports in a single file to identify imports that are never used
    (zombies) when analyzing with the `analyze` command.
    """
    main_file = tmp_path / "main.py"
    main_file.write_text(
        "import requests\n" "import numpy\n" "requests.get('https://example.com')\n",
        encoding="utf-8",
    )

    result = run_cli(["analyze", str(main_file)])
    output = result["stdout"].lower()

    assert result["returncode"] == 0
    assert "zombie dependencies" in output
    assert "• numpy" in output


def test_analyze_can_identify_ghost_dependencies(tmp_path: Path):
    """
    US04 (analyze) - As a developer, I want the tool to identify
    unresolved usages in a single file when analyzing with `analyze`.
    """
    main_file = tmp_path / "main.py"
    main_file.write_text(
        "import requests\n"
        "import boto3\n"
        "\n"
        "requests.get('https://example.com')\n"
        "client = boto3.client('s3')\n",
        encoding="utf-8",
    )

    result = run_cli(["analyze", str(main_file)])
    output = result["stdout"].lower()

    assert result["returncode"] == 0
    assert "ghost dependencies" in output or "zombie dependencies" in output


def test_analyze_can_check_outdated_dependencies():
    """
    US05 (analyze) - As a developer, I want the tool to query PyPI
    for outdated dependencies when analyzing a single requirements file
    with the `analyze` command.
    """
    req_file = str(FIXTURE_DIR / "requirements.txt")

    result = run_cli(["analyze", req_file])
    output = result["stdout"].lower()

    assert result["returncode"] == 0
    assert "status dependencies" in output

    for dep in DECLARED:
        assert f"• {dep}" in output

    assert "installed:" in output
    assert "latest:" in output
    assert "status:" in output


def test_analyze_can_export_report_to_csv(tmp_path: Path):
    """
    US07 (analyze) - As a developer, I want to export the analysis
    of a single file to CSV format using the --output flag with
    the `analyze` command.
    """
    req_file = str(FIXTURE_DIR / "requirements.txt")
    output_file = tmp_path / "report.csv"

    result = run_cli(["analyze", req_file, "--output", str(output_file)])

    assert result["returncode"] == 0
    assert output_file.exists()

    csv_content = output_file.read_text(encoding="utf-8")
    csv_lower = csv_content.lower()

    assert "type" in csv_lower
    assert "name" in csv_lower

    for dep in DECLARED:
        assert dep in csv_lower
