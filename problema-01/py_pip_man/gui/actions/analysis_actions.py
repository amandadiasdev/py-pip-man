import os
from tkinter import filedialog, messagebox

from py_pip_man.gui.state import state
from py_pip_man.core.analyzers.coordinator import analyze_file, analyze_project
from py_pip_man.gui.services import build_table_rows
from py_pip_man.gui.actions.view_actions import (
    update_path_label,
    update_metrics,
    update_filter_labels,
    fill_table,
)

def analyze_file_action():
    """
    Opens a file selector and runs the analysis on a single file.

    Uses analyze_file from the coordinator and handles possible
    read errors and inconsistent return data.
    """
    path = filedialog.askopenfilename(
        title="Select a file",
        filetypes=[
            ("Supported Files", "*.py *.txt"),
            ("Python", "*.py"),
            ("Requirements Files", "*.txt"),
            ("All Files", "*.*"),
        ],
    )

    if not path:
        return

    state["selected_path"] = path
    state["selected_type"] = "file"
    state["lbl_file"].config(text=f"Selected file: {os.path.basename(path)}")
    state["btn_analyze"].config(state="normal")


def analyze_project_action():
    """
    Opens a directory selector and prepares the analysis for a project.

    Updates the global state with the selected project path and enables
    the analysis button in the GUI.
    """
    path = filedialog.askdirectory(title="Select project folder")

    if not path:
        return

    state["selected_path"] = path
    state["selected_type"] = "project"
    state["lbl_file"].config(text=f"Selected project: {os.path.basename(path)}")
    state["btn_analyze"].config(state="normal")

def run_analysis():
    """
    Executes the analysis based on the selected path and type.

    Calls the appropriate coordinator function (analyze_file or analyze_project),
    validates the returned result, and delegates further processing.

    Handles UI state updates and error feedback in case of failures.
    """
    path = state["selected_path"]
    analysis_type = state["selected_type"]

    if not path:
        return

    state["btn_analyze"].config(state="disabled")
    state["lbl_file"].config(text="Analyzing... please wait")
    state["root"].update()

    try:
        if analysis_type == "file":
            graph, result = analyze_file(path)
        else:
            graph, result = analyze_project(path)

        if result is None or not isinstance(result, dict):
            raise ValueError("Invalid result format")

        process_analysis_result(graph, result, path, analysis_type)

    except (ValueError, OSError) as error:
        messagebox.showerror("Analysis error", str(error))
        state["lbl_file"].config(text=f"Selected: {os.path.basename(path)}")
        state["btn_analyze"].config(state="normal")

def process_analysis_result(graph, result: dict, path: str, analysis_type: str):
    """
    Processes the analysis result and updates the global state and GUI.

    Centralizes the integration between the analysis layer (coordinator)
    and the GUI, preparing data for display.

    Parameters:
        graph: Dependency graph returned by the analysis.
        result (dict): Analysis result.
        path (str): Path of the analyzed file or project.
        analysis_type (str): Type of analysis ("file" or "project").
    """
    
    state["graph"] = graph
    state["result"] = result
    state["table_rows"] = build_table_rows(result)
    state["analyzed_path"] = path
    state["analysis_type"] = analysis_type

    update_path_label()
    update_metrics()
    update_filter_labels()
    fill_table()