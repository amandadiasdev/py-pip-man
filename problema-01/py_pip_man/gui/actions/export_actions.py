import os
import csv
from tkinter import filedialog, messagebox

from py_pip_man.gui.state import state
from py_pip_man.gui.services import calculate_counters
from py_pip_man.gui.report_pdf import generate_pdf_report
from py_pip_man.gui.constants import LOGO_PATH

def export_csv():
    """
    Exports the current table data to a CSV file.

    Opens a file dialog for the user to choose the save location, writes
    the table rows (dependency name and status) into a CSV file, and
    displays success or error messages accordingly.

    If there is no data available, a warning is shown.
    """
    if not state["table_rows"]:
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
        with open(path, "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(["dependency", "status", "size_kb", "age_days"])
            for row in state["table_rows"]:
                writer.writerow([row["name"], row["status"], row.get("size_kb", 0.0), row.get("age_days", 0)])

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