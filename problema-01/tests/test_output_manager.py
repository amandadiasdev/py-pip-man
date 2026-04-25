"""
Tests for core.output.output_manager.

The output_manager transforms dependency analysis results into files on disk.
It exposes three writers and one dispatcher:

    save_json_report   — writes a single JSON file from any dict.
    save_multiple_csv_reports — writes one CSV per non-empty section.
    save_csv_report    — writes a single CSV with all sections merged, adding
                         a "type" column to identify each row's origin.
    export_results     — dispatches to save_json_report or save_csv_report
                         based on format_type; raises ValueError for unknown formats.

All tests use pytest's tmp_path fixture so no files survive between runs.

The standard analysis result structure used throughout these tests is:
    {
        "<category>": {
            "type": "<category>_dependencies",
            "items": [ {"name": ..., ...}, ... ]
        }
    }

Test coverage:
    save_json_report:
        - Output file contains valid JSON matching the input dict.
        - Return value is the filepath that was written.
        - Empty dict produces an empty JSON object.

    save_multiple_csv_reports:
        - One CSV file is created per non-empty section.
        - Empty sections are skipped (no file created).
        - Each CSV filename follows the pattern {filepath}_{type}.csv.
        - Return value is the base filepath.

    save_csv_report:
        - Output CSV contains one row per item across all sections.
        - Each row has a "type" column matching its section type.
        - Empty sections produce no rows but no error.
        - Result with no items at all produces no CSV file.
        - Return value is the filepath that was written (with .csv extension).

    export_results:
        - format_type="json" delegates to save_json_report.
        - format_type="csv" delegates to save_csv_report.
        - format_type is case-insensitive.
        - Unknown format raises ValueError.
"""

import csv
import json

import pytest

from py_pip_man.core.output.output_manager import (
    export_results,
    save_csv_report,
    save_json_report,
    save_multiple_csv_reports,
    EXPORT_FORMATS,
)


@pytest.fixture
def sample_result():
    """Minimal analysis result with two sections, each containing one item."""
    return {
        "ghost_dependencies": {
            "type": "ghost_dependencies",
            "items": [{"name": "numpy", "file": None, "line": None}],
        },
        "zombie_dependencies": {
            "type": "zombie_dependencies",
            "items": [{"name": "pandas", "file": None, "line": None}],
        },
    }


@pytest.fixture
def empty_result():
    """Analysis result where both sections exist but have no items."""
    return {
        "ghost_dependencies": {"type": "ghost_dependencies", "items": []},
        "zombie_dependencies": {"type": "zombie_dependencies", "items": []},
    }


def test_save_json_report_writes_valid_json(tmp_path, sample_result):
    """Written file deserializes back to the original dict."""
    filepath = str(tmp_path / "report.json")
    save_json_report(sample_result, filepath)

    with open(filepath, encoding="utf-8") as f:
        loaded = json.load(f)

    assert loaded == sample_result


def test_save_json_report_returns_filepath(tmp_path, sample_result):
    """Return value is the filepath that was written."""
    filepath = str(tmp_path / "report.json")
    result = save_json_report(sample_result, filepath)

    assert result == filepath


def test_save_json_report_empty_dict(tmp_path):
    """Empty dict produces a valid JSON file containing an empty object."""
    filepath = str(tmp_path / "empty.json")
    save_json_report({}, filepath)

    with open(filepath, encoding="utf-8") as f:
        loaded = json.load(f)

    assert loaded == {}


def test_save_multiple_csv_reports_creates_one_file_per_section(
    tmp_path, sample_result
):
    """Two non-empty sections produce two separate CSV files."""
    base = str(tmp_path / "report")
    save_multiple_csv_reports(sample_result, base)

    assert (tmp_path / "report_ghost_dependencies.csv").exists()
    assert (tmp_path / "report_zombie_dependencies.csv").exists()


def test_save_multiple_csv_reports_skips_empty_sections(tmp_path, empty_result):
    base = str(tmp_path / "report")
    save_multiple_csv_reports(empty_result, base)

    files = list(tmp_path.iterdir())
    assert files == []


def test_save_multiple_csv_reports_mixed_sections(tmp_path):
    result = {
        "ghost_dependencies": {
            "type": "ghost_dependencies",
            "items": [{"name": "numpy"}],
        },
        "zombie_dependencies": {
            "type": "zombie_dependencies",
            "items": [],
        },
    }
    base = str(tmp_path / "report")
    save_multiple_csv_reports(result, base)

    assert (tmp_path / "report_ghost_dependencies.csv").exists()
    assert not (tmp_path / "report_zombie_dependencies.csv").exists()


def test_save_multiple_csv_reports_returns_base_filepath(tmp_path, sample_result):
    base = str(tmp_path / "report")
    returned = save_multiple_csv_reports(sample_result, base)

    assert returned == base


def test_save_csv_report_creates_file(tmp_path, sample_result):
    """A CSV file is created at {filepath}.csv."""
    base = str(tmp_path / "report")
    save_csv_report(sample_result, base)

    assert (tmp_path / "report.csv").exists()


def test_save_csv_report_row_count(tmp_path, sample_result):
    """CSV contains one data row per item across all sections."""
    base = str(tmp_path / "report")
    save_csv_report(sample_result, base)

    with open(tmp_path / "report.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 2


def test_save_csv_report_type_column_present(tmp_path, sample_result):
    """Each row contains a 'type' column matching its section type."""
    base = str(tmp_path / "report")
    save_csv_report(sample_result, base)

    with open(tmp_path / "report.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    types = {row["type"] for row in rows}
    assert types == {"ghost_dependencies", "zombie_dependencies"}


def test_save_csv_report_name_column_present(tmp_path, sample_result):
    """Each row contains the item fields (e.g. 'name')."""
    base = str(tmp_path / "report")
    save_csv_report(sample_result, base)

    with open(tmp_path / "report.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    names = {row["name"] for row in rows}
    assert names == {"numpy", "pandas"}


def test_save_csv_report_empty_sections_produce_no_rows(tmp_path, empty_result):
    """Empty sections contribute no rows; no CSV file is created."""
    base = str(tmp_path / "report")
    save_csv_report(empty_result, base)

    assert not (tmp_path / "report.csv").exists()


def test_save_csv_report_returns_written_filepath(tmp_path, sample_result):
    """Return value is the filepath of the written file (with .csv extension)."""
    base = str(tmp_path / "report")
    returned = save_csv_report(sample_result, base)

    assert returned == base + ".csv"


def test_export_results_json_creates_json_file(tmp_path, sample_result):
    """format_type='json' writes a JSON file."""
    filepath = str(tmp_path / "report.json")
    export_results(sample_result, filepath, format_type="json")

    assert (tmp_path / "report.json").exists()


def test_export_results_csv_creates_csv_file(tmp_path, sample_result):
    """format_type='csv' writes a CSV file."""
    base = str(tmp_path / "report")
    export_results(sample_result, base, format_type="csv")

    assert (tmp_path / "report.csv").exists()


def test_export_results_format_type_is_case_insensitive(tmp_path, sample_result):
    """format_type is normalized to lowercase before dispatch."""
    filepath = str(tmp_path / "report.json")
    export_results(sample_result, filepath, format_type="JSON")

    assert (tmp_path / "report.json").exists()


def test_export_results_unknown_format_raises_value_error(tmp_path, sample_result):
    """Unsupported format_type raises ValueError with a descriptive message."""
    with pytest.raises(ValueError, match="Unsupported format"):
        export_results(sample_result, str(tmp_path / "report"), format_type="xml")


def test_export_results_delegates_to_json(tmp_path, sample_result):
    """Export results using JSON format via dispatcher."""
    filepath = str(tmp_path / "report.json")
    export_results(sample_result, filepath, format_type="json")

    assert (tmp_path / "report.json").exists()


def test_export_results_delegates_to_csv(tmp_path, sample_result):
    """Export results using CSV format via dispatcher."""
    base = str(tmp_path / "report")
    export_results(sample_result, base, format_type="csv")

    assert (tmp_path / "report.csv").exists()


def test_export_results_is_case_insensitive_alt(tmp_path, sample_result):
    """Handle case-insensitive format types in dispatcher."""
    filepath = str(tmp_path / "report.json")
    export_results(sample_result, filepath, format_type="JsOn")

    assert (tmp_path / "report.json").exists()


def test_export_formats_dictionary_has_correct_mappings():
    """Verify that EXPORT_FORMATS maps keys to correct functions."""
    assert EXPORT_FORMATS["json"] == save_json_report
    assert EXPORT_FORMATS["csv"] == save_csv_report
