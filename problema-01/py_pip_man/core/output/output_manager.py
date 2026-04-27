"""
Analysis Results Exporter

This module provides utility functions to transform dependency analysis
dictionaries into human-readable and machine-processable formats.
It supports JSON serialization and CSV flattening, specifically designed
to handle 'ghost', 'zombie', 'missing', and 'unused' dependency lists.
"""

import json
from pandas import DataFrame
from typing import Dict, List, Callable


def save_json_report(analysis_results: Dict[str, List[str]], filepath: str) -> str:
    """
    Exports the analysis results to a formatted JSON file.

    """
    if not filepath.lower().endswith(".json"):
        filepath += ".json"

    try:

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(analysis_results, f, indent=4, ensure_ascii=False)
        return filepath

    except (PermissionError, OSError) as e:
        print(f"Error saving JSON: {e}")
        raise


def save_multiple_csv_reports(result: Dict, filepath: str) -> str:
    """
    Save one CSV per analyzer section.
    """

    for section in result.values():
        items = section.get("items", [])
        if not items:
            continue  # skip empty sections

        dict_items = [item for item in items if isinstance(item, dict)]
        if not dict_items:
            continue  # skip sections that contain only non-tabular data

        df = DataFrame(dict_items)
        full_filepath = f"{filepath}_{section.get('type', 'unknown')}.csv"
        df.to_csv(full_filepath, index=False)

    return filepath


def save_csv_report(result: Dict, filepath: str) -> str:
    """
    Flats and consolidates all result sections into a single CSV file.

    """
    if not filepath.lower().endswith(".csv"):
        filepath += ".csv"

    try:
        rows = []

        for section in result.values():

            try:
                section_type = section.get("type", "unknown")
                for item in section.get("items", []):
                    if not isinstance(item, dict):
                        continue
                    item_with_type = {"type": section_type, **item}
                    rows.append(item_with_type)

            except (KeyError, TypeError) as e:
                print(
                    f"Warning: Skipping section'{section}' due to a formatting error: {e}"
                )
                continue
            

        if rows:
            df = DataFrame(rows)
            df.to_csv(filepath, index=False)

        return filepath

    except Exception as e:
        print(f"Critical error while generating CSV: {e}")
        raise


EXPORT_FORMATS: Dict[str, Callable[[Dict, str], str]] = {
    "json": save_json_report,
    "csv": save_csv_report,
}


def export_results(
    analysis_results: Dict[str, List[str]], filepath: str, format_type: str = "json"
) -> None:
    """
    Orchestrates the export of data based on the chosen format (JSON or CSV).

    """
    format_type = format_type.lower()

    exporter = EXPORT_FORMATS.get(format_type)

    if not exporter:
        raise ValueError(
            f"Unsupported format: '{format_type}'. Available: {list(EXPORT_FORMATS.keys())}"
        )

    exporter(analysis_results, filepath)
