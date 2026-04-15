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
    Opens a file selector and prepares the analysis for a single file.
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
    """
    path = state.get("selected_path")
    analysis_type = state.get("selected_type")

    if not path:
        messagebox.showwarning("Warning", "Please select a file or project first.")
        return

    state["btn_analyze"].config(state="disabled")
    state["lbl_file"].config(text="Analyzing... please wait")
    state["root"].update()

    try:
        if analysis_type == "file":
            graph, result = analyze_file(path)

        elif analysis_type == "project":
            ignored_input = ""

            if state.get("entry_ignore") is not None:
                ignored_input = state["entry_ignore"].get().strip()

            ignored_paths = [
                item.strip()
                for item in ignored_input.split(",")
                if item.strip()
            ]

            state["ignored_paths"] = ignored_paths

            graph, result = analyze_project(
                path,
                ignored_paths=ignored_paths,
            )

        else:
            raise ValueError("Invalid analysis type.")

        if result is None or not isinstance(result, dict):
            raise ValueError("Invalid result format.")

        process_analysis_result(graph, result, path, analysis_type)

    except (ValueError, OSError, KeyError) as error:
        messagebox.showerror("Analysis error", str(error))

        if analysis_type == "file":
            state["lbl_file"].config(
                text=f"Selected file: {os.path.basename(path)}"
            )
        else:
            state["lbl_file"].config(
                text=f"Selected project: {os.path.basename(path)}"
            )

    finally:
        state["btn_analyze"].config(state="normal")


def process_analysis_result(graph, result: dict, path: str, analysis_type: str):
    """
    Processes the analysis result and updates the global state and GUI.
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