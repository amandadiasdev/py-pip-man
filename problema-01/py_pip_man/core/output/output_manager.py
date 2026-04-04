"""
Analysis Results Exporter

This module provides utility functions to transform dependency analysis 
dictionaries into human-readable and machine-processable formats. 
It supports JSON serialization and CSV flattening, specifically designed 
to handle 'ghost', 'zombie', 'missing', and 'unused' dependency lists.
"""
import json
from pandas import DataFrame

from typing import Dict, List

def save_json_report(analysis_results: Dict[str, List[str]], filepath: str) -> str:
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(analysis_results, f, indent=4, ensure_ascii=False)
    return filepath

def save_multiple_csv_reports(result: Dict, filepath: str) -> str:
    """
    Save one CSV per analyzer section.
    """

    for section in result.values():
        items = section.get("items", [])
        if not items:
            continue  # skip empty sections

        df = DataFrame(items)
        full_filepath = f"{filepath}_{section['type']}.csv"
        df.to_csv(full_filepath, index=False)

    return filepath

def save_csv_report(result: Dict, filepath: str) -> str:
    rows = []

    for section in result.values():
        section_type = section["type"]
        for item in section.get("items", []):
            item_with_type = {"type": section_type, **item}
            rows.append(item_with_type)

    if rows:
        df = DataFrame(rows)
        df.to_csv(f"{filepath}.csv", index=False)

    return filepath

def export_results(analysis_results: Dict[str, List[str]], filepath: str, format_type: str = "json") -> None:
    
    format_type = format_type.lower()
    
    if format_type == "json":
        save_json_report(analysis_results, filepath)
    elif format_type == "csv":
        save_csv_report(analysis_results, filepath)
    else:
        raise ValueError(f"Unsupported format: '{format_type}'. Choose 'json' or 'csv'.")
