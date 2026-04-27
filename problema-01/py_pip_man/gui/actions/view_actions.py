import os
import tkinter as tk
from py_pip_man.gui.state import state
from py_pip_man.gui.services import calculate_counters, filter_rows
from py_pip_man.gui.constants import BG, TAB_ON, T_TITLE, T_MID
from py_pip_man.gui.actions.chart_actions import update_chart
from py_pip_man.gui.constants import BG, TAB_ON, T_TITLE, T_MID, DEPENDENCY_TYPES


def update_metrics():
    """
    Updates the metric cards displayed in the GUI.

    Retrieves the latest counters from the analysis result and updates
    the corresponding labels in the interface.
    """
    counters = calculate_counters(state["result"])

    mapping = {
        "all": "val_total",
        "ghost": "val_ghost",
        "zombie": "val_zombie",
        "missing": "val_missing",
        "unused": "val_unused",
        "outdated": "val_outdated",
    }

    for key, state_key in mapping.items():
        state[state_key].config(text=str(counters[key]))


def update_filter_labels():
    """
    Updates filter button labels with dynamic counts.

    Uses the analysis counters to display the number of items in each
    category directly in the filter buttons.
    """
    counters = calculate_counters(state["result"])

    labels = {"all": f"Total ({counters['all']})"}

    for _, status, label in DEPENDENCY_TYPES:
        labels[status] = f"{label} ({counters[status]})"

    labels["charts"] = "Charts"

    for key, button in state["filter_buttons"].items():
        button.config(text=labels[key])


def fill_table():
    """
    Populates the table with rows based on the active filter.

    Clears existing rows from the Treeview and inserts only the rows
    that match the current filter selection. When an analysis has been
    run but produced no rows, inserts a single empty-state row.
    """
    tree = state["tree"]
    if tree is None:
        return

    for item in tree.get_children():
        tree.delete(item)

    filtered_rows = filter_rows(state["table_rows"], state["active_filter"])

    if not filtered_rows and state["result"]:
        tree.insert(
            "",
            "end",
            values=("✓ No issues found", "", "", ""),
            tags=("empty",),
        )
        return

    for row in filtered_rows:
        tree.insert(
            "",
            "end",
            values=(
                row["name"],
                row["status"].upper(),
                row["size_kb"],
                row["age_days"],
            ),
            tags=("r",),
        )


def apply_filter(key: str):
    """
    Applies a filter to the displayed data or switches to chart view.

    Updates the active filter state, adjusts button styles, and toggles
    between the table view and chart visualization accordingly.
    """
    state["active_filter"] = key

    for name, button in state["filter_buttons"].items():
        active = name == key
        button.config(bg=TAB_ON if active else BG, fg="white" if active else T_MID)

    if key == "charts":
        state["table_container"].pack_forget()

        if state["chart_frame"] is None:
            state["chart_frame"] = tk.Frame(
                state["table_container"].master,
                bg=BG,
            )

        state["chart_frame"].pack(fill="both", expand=True)
        update_chart()

    else:
        if state["chart_frame"] is not None:
            state["chart_frame"].pack_forget()

        state["table_container"].pack(fill="both", expand=True)
        fill_table()


def update_path_label():
    """
    Updates the label displaying the analyzed file or project.

    Shows a default message when no path is selected, otherwise displays
    the name of the analyzed file or project based on the analysis type.
    """
    path = state["analyzed_path"]
    analysis_type = state["analysis_type"]

    if not path:
        state["lbl_file"].config(
            text="Select a Python/requirements file or a project folder"
        )
        return

    name = os.path.basename(path)

    if analysis_type == "file":
        text = f"File analyzed: {name}"
    else:
        text = f"Project analyzed: {name}"

    state["lbl_file"].config(text=text)
