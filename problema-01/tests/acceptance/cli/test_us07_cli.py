import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from conftest import run_cli, FIXTURE_DIR, DECLARED, GHOST


def test_developer_can_export_report_to_csv(tmp_path: Path):
    """
    US07 - As a developer, I want to export the project dependencies report
    in CSV format, to track evolution over time and perform additional
    analyses.

    This test runs the analysis on the FakeProject and uses the --output
    flag to generate a CSV file in a temporary directory. It verifies
    the file creation and inspects its contents for expected headers
    and dependency records.
    """
    output_file = tmp_path / "report.csv"

    result = run_cli(["check", str(FIXTURE_DIR), "--output", str(output_file)])

    assert result["returncode"] == 1
    assert output_file.exists()

    csv_content = output_file.read_text(encoding="utf-8")
    csv_lower = csv_content.lower()

    assert "type" in csv_lower
    assert "name" in csv_lower

    assert "declared_dependencies" in csv_lower
    assert "ghost_dependencies" in csv_lower

    for dep in DECLARED:
        assert dep in csv_lower

    for ghost in GHOST:
        assert ghost in csv_lower
