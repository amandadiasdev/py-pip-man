import os
import csv
from tkinter import filedialog, messagebox

from py_pip_man.gui.state import state
from py_pip_man.gui.services import calculate_counters
from py_pip_man.gui.report_pdf import generate_pdf_report
from py_pip_man.gui.constants import LOGO_PATH


def _build_note(status: str, age_days: int, age_hours: int) -> str:
    """
    Builds a human-readable note for an outdated dependency row.

    Args:
        status: dependency status (e.g. "outdated", "up_to_date").
        age_days: number of days since the latest version was published.
        age_hours: total number of hours since the latest version was published.

    Returns:
        A descriptive string, or empty string when no note applies.
    """
    if status != "outdated":
        return ""

    if age_hours == 0:
        return "New version released less than an hour ago"

    if age_hours < 24:
        hour_word = "hour" if age_hours == 1 else "hours"
        return f"New version released {age_hours} {hour_word} ago"

    day_word = "day" if age_days == 1 else "days"
    note = f"New version released {age_days} {day_word} ago"
    return note


def _get_names(result: dict, key: str) -> set:
    """
    Extracts the set of dependency names from a result section.

    Args:
        result: full analysis result dict.
        key: section key (e.g. "ghost_dependencies").

    Returns:
        Set of package name strings found in that section.
    """
    block = result.get(key, {})
    items = block.get("items", []) if isinstance(block, dict) else []
    names = {
        item.get("name")
        for item in items
        if isinstance(item, dict) and item.get("name")
    }
    return names


def _build_csv_rows(result: dict) -> list:
    """
    Aggregates analysis results into one row per dependency.

    Each row contains the package name, size, version status, a human-readable
    note, and checkmarks indicating which issue categories apply.

    Args:
        result: full analysis result dict returned by the coordinator.

    Returns:
        List of dicts ready to be written as CSV rows, sorted by name.
    """
    ghost_names = _get_names(result, "ghost_dependencies")
    zombie_names = _get_names(result, "zombie_dependencies")
    missing_names = _get_names(result, "missing_dependencies")
    unused_names = _get_names(result, "unused_dependencies")

    package_metrics: dict = {}

    outdated_items = result.get("outdated_dependencies", {}).get("items", [])
    for item in outdated_items:
        name = item.get("name")
        if not name:
            continue
        package_metrics[name] = {
            "size_kb": item.get("size_kb", 0.0),
            "status": item.get("status", "-"),
            "age_days": item.get("age_days", 0),
            "age_hours": item.get("age_hours", 0),
        }

    declared_age: dict = {}

    declared_items = result.get("declared_dependencies", {}).get("items", [])
    for item in declared_items:
        name = item.get("name")
        if not name:
            continue
        declared_age[name] = item.get("age_days", 0)
        if name not in package_metrics:
            package_metrics[name] = {
                "size_kb": item.get("size_kb", 0.0),
                "status": "declared",
                "age_days": item.get("age_days", 0),
                "age_hours": item.get("age_hours", 0),
            }

    all_names = (
        set(package_metrics.keys())
        | ghost_names
        | zombie_names
        | missing_names
        | unused_names
    )

    _EMPTY_METRICS = {"size_kb": 0.0, "status": "-", "age_days": 0, "age_hours": 0}

    def check(names: set, name: str) -> str:
        return "✓" if name in names else "✗"

    rows = []
    for name in sorted(all_names):
        metrics = package_metrics.get(name, _EMPTY_METRICS)
        note = _build_note(
            status=metrics["status"],
            age_days=metrics["age_days"],
            age_hours=metrics["age_hours"],
        )
        rows.append(
            {
                "dependency": name,
                "size_kb": metrics["size_kb"],
                "current_version_age_days": declared_age.get(name, 0),
                "status": metrics["status"],
                "note": note,
                "ghost": check(ghost_names, name),
                "zombie": check(zombie_names, name),
                "missing": check(missing_names, name),
                "unused": check(unused_names, name),
            }
        )

    return rows


def export_csv():
    """
    Exports the analysis results to a CSV file with one row per dependency.

    Opens a file dialog for the user to choose the save location, aggregates
    the analysis result into one row per package, and writes the CSV.

    If there is no data available, a warning is shown.
    """
    if not state["result"]:
        messagebox.showwarning("Export CSV", "No data to export.")
        return

    path = filedialog.asksaveasfilename(
        title="Save CSV",
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        initialfile="dependency_results.csv",
    )

    if not path:
        return

    try:
        rows = _build_csv_rows(state["result"])

        with open(path, "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(
                [
                    "dependency",
                    "size_kb",
                    "current_version_age_days",
                    "status",
                    "note",
                    "ghost",
                    "zombie",
                    "missing",
                    "unused",
                ]
            )
            for row in rows:
                writer.writerow(
                    [
                        row["dependency"],
                        row["size_kb"],
                        row["current_version_age_days"],
                        row["status"],
                        row["note"],
                        row["ghost"],
                        row["zombie"],
                        row["missing"],
                        row["unused"],
                    ]
                )

        messagebox.showinfo("Export CSV", f"File saved:\n{path}")

    except OSError as error:
        messagebox.showerror("Error exporting CSV", str(error))


def export_report():
    """
    Generates and exports a PDF report based on the analysis results.

    Collects analysis data, including counters, table rows, and dependency
    graph, formats it into a structured report payload, and delegates the
    PDF generation to the report service.

    Displays success or error messages depending on the outcome.

    If there is no analysis result available, a warning is shown.
    """
    if not state["result"]:
        messagebox.showwarning("Export Report", "No data to export.")
        return

    path = filedialog.asksaveasfilename(
        title="Save Report",
        defaultextension=".pdf",
        filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        initialfile="dependency_report.pdf",
    )

    if not path:
        return

    try:
        counters = calculate_counters(state["result"])

        analyzed_name = "---"
        if state["analyzed_path"]:
            analyzed_name = os.path.basename(state["analyzed_path"])

        report_data = {
            "analysis_type": state["analysis_type"] or "---",
            "analyzed_name": analyzed_name,
            "analyzed_path": state["analyzed_path"] or "---",
            "counters": counters,
            "rows": state["table_rows"],
            "graph": state["graph"],
        }

        generate_pdf_report(path, LOGO_PATH, report_data)

        messagebox.showinfo("Export Report", f"File saved:\n{path}")

    except OSError as error:
        messagebox.showerror("Error exporting report", str(error))
    except ValueError as error:
        messagebox.showerror("Report data error", str(error))
