import os
import sys
import csv
import subprocess
import tkinter as tk
from py_pip_man.gui.report_pdf import generate_pdf_report
from py_pip_man.core.analyzers.coordinator import analyze_file, analyze_project
from tkinter import ttk, filedialog, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

try:
    from PIL import Image, ImageTk
except ModuleNotFoundError:
    Image = None
    ImageTk = None

BG = "#08142B"
HDR_BG = "#091531"
CARD = "#0B1833"
PRI = "#4D59B1"
PRI2 = "#CE73D7"
TAB_ON = "#314C9A"
T_TITLE = "#F4F7FF"
T_MAIN = "#D8DDF1"
T_MID = "#B0BCE0"
BORDER = "#2B3E68"
BLUE = "#57A7FF"

LOGO_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "logo.png"))

state = {
    "root": None,
    "tree": None,
    "logo_ref": None,
    "lbl_file": None,
    "val_total": None,
    "val_ghost": None,
    "val_zombie": None,
    "val_missing": None,
    "val_unused": None,
    "filter_buttons": {},
    "active_filter": "all",
    "table_rows": [],
    "result": {},
    "graph": None,
    "analyzed_path": None,
    "analysis_type": None,
    "val_declared": None,
    "chart_frame": None,
    "table_container": None,
    "chart_canvas": None,
    "btn_analyze": None,
    "selected_path": None,
    "selected_type": None,
}


def open_file(path):
    """Opens a file using the operating system's default application."""
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])
    except OSError as error:
        messagebox.showerror("Error opening file", str(error))


def get_items(result, key):
    """
    Returns a list of items from a given category of the analysis result.

    Handles different return formats from the coordinator:
    - Dicts in the format: {"key": {"items": [...]}}
    - Direct lists: {"key": [...]}
    - Key variations with "_" or "-"

    Parameters:
        result (dict): Dictionary returned by the coordinator.
        key (str): Name of the category to extract.

    Returns:
        list: List of items from the category, or empty list if not found.
    """
    block = result.get(key)

    if block is None:
        if "_" in key:
            block = result.get(key.replace("_", "-"))
        elif "-" in key:
            block = result.get(key.replace("-", "_"))

    if isinstance(block, dict):
        items = block.get("items", [])
        if isinstance(items, list):
            return items

    if isinstance(block, list):
        return block

    return []


def extract_item_name(item):
    """Extracts the name from an item regardless of its format."""
    if isinstance(item, dict):
        return item.get("name", item.get("nome", "-"))
    return str(item)


def build_table_rows(result: dict) -> list:
    """
    Builds the list of rows to be displayed in the interface table.

    Each row contains the dependency name and its status
    (declared, ghost, zombie, missing, unused).

    Parameters:
        result (dict): Result returned by the analysis.

    Returns:
        list: List of dicts in the format:
              {"nome": str, "status": str}
    """
    rows = []

    categories = [
        ("declared_dependencies", "declared"),
        ("ghost_dependencies", "ghost"),
        ("zombie_dependencies", "zombie"),
        ("missing_dependencies", "missing"),
        ("unused_dependencies", "unused"),
    ]

    for key, status in categories:
        for item in get_items(result, key):
            rows.append(
                {
                    "nome": extract_item_name(item),
                    "status": status,
                }
            )

    rows.sort(key=lambda item: (item["status"], item["nome"]))
    return rows


def calculate_counters(result: dict) -> dict:
    """
    Calculates dependency metrics for display in the interface cards.

    Parameters:
        result (dict): Analysis result.

    Returns:
        dict: Dictionary with the count of each dependency type:
              {
                  "all": int,
                  "declared": int,
                  "ghost": int,
                  "zombie": int,
                  "missing": int,
                  "unused": int
              }
    """
    declared = len(get_items(result, "declared_dependencies"))
    ghost = len(get_items(result, "ghost_dependencies"))
    zombie = len(get_items(result, "zombie_dependencies"))
    missing = len(get_items(result, "missing_dependencies"))
    unused = len(get_items(result, "unused_dependencies"))

    total = declared + ghost + zombie + missing + unused

    return {
        "all": total,
        "declared": declared,
        "ghost": ghost,
        "zombie": zombie,
        "missing": missing,
        "unused": unused,
    }


def filter_rows(rows: list, active_filter: str) -> list:
    """Filters rows based on the selected filter."""
    if active_filter == "all":
        return rows
    return [row for row in rows if row["status"] == active_filter]


def update_metrics():
    """Updates the metric cards."""
    counters = calculate_counters(state["result"])

    state["val_total"].config(text=str(counters["all"]))
    state["val_declared"].config(text=str(counters["declared"]))
    state["val_ghost"].config(text=str(counters["ghost"]))
    state["val_zombie"].config(text=str(counters["zombie"]))
    state["val_missing"].config(text=str(counters["missing"]))
    state["val_unused"].config(text=str(counters["unused"]))


def update_filter_labels():
    """Updates filter button labels with dynamic counts."""
    counters = calculate_counters(state["result"])

    labels = {
        "all": f"All ({counters['all']})",
        "declared": f"Declared ({counters['declared']})",
        "ghost": f"Ghost ({counters['ghost']})",
        "zombie": f"Zombie ({counters['zombie']})",
        "missing": f"Missing ({counters['missing']})",
        "unused": f"Unused ({counters['unused']})",
        "outdated": "Outdated",
        "charts": "Charts",
    }

    for key, button in state["filter_buttons"].items():
        button.config(text=labels[key])


def fill_table():
    """Fills the Treeview based on the active filter."""
    tree = state["tree"]
    if tree is None:
        return

    for item in tree.get_children():
        tree.delete(item)

    filtered_rows = filter_rows(state["table_rows"], state["active_filter"])

    for row in filtered_rows:
        tree.insert("", "end", values=(row["nome"], row["status"].upper()), tags=("r",))


def apply_filter(key: str):
    state["active_filter"] = key

    for name, button in state["filter_buttons"].items():
        active = name == key
        button.config(bg=TAB_ON if active else BG, fg=T_TITLE if active else T_MID)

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
    """Updates the text in the upload card."""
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


def export_csv():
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
            writer.writerow(["dependency", "status"])
            for row in state["table_rows"]:
                writer.writerow([row["nome"], row["status"]])

        messagebox.showinfo("Export CSV", f"File saved:\n{path}")

    except OSError as error:
        messagebox.showerror("Error exporting CSV", str(error))


def export_report():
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
            "tipo_analise": state["analysis_type"] or "---",
            "nome_analisado": analyzed_name,
            "caminho_analisado": state["analyzed_path"] or "---",
            "contadores": counters,
            "linhas": state["table_rows"],
            "grafo": state["graph"],
        }

        generate_pdf_report(path, LOGO_PATH, report_data)

        messagebox.showinfo("Export Report", f"File saved:\n{path}")

    except OSError as error:
        messagebox.showerror("Error exporting report", str(error))
    except ValueError as error:
        messagebox.showerror("Report data error", str(error))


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


def analyze_file_action():
    """
    Opens a file selector and runs the analysis on a single file.

    Uses analyze_file from the coordinator and handles possible
    read errors and inconsistent return data.
    """
    path = filedialog.askopenfilename(
        title="Select file",
        filetypes=[
            ("Supported files", "*.py *.txt"),
            ("Python", "*.py"),
            ("Requirements", "*.txt"),
            ("All", "*.*"),
        ],
    )

    if not path:
        return

    state["selected_path"] = path
    state["selected_type"] = "file"
    state["lbl_file"].config(text=f"Selected file: {os.path.basename(path)}")
    state["btn_analyze"].config(state="normal")


def analyze_project_action():
    path = filedialog.askdirectory(title="Select project folder")

    if not path:
        return

    state["selected_path"] = path
    state["selected_type"] = "project"
    state["lbl_file"].config(text=f"Selected project: {os.path.basename(path)}")
    state["btn_analyze"].config(state="normal")


def configure_style():
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "T.Treeview",
        background=BG,
        fieldbackground=BG,
        foreground=T_MAIN,
        rowheight=40,
        borderwidth=0,
        relief="flat",
        font=("Helvetica", 11),
    )

    style.configure(
        "T.Treeview.Heading",
        background="#11264A",
        foreground=T_MID,
        font=("Helvetica", 10, "bold"),
        relief="flat",
        borderwidth=0,
    )

    style.map(
        "T.Treeview",
        background=[("selected", "#243A69")],
        foreground=[("selected", T_TITLE)],
    )

    style.layout("T.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    style.configure(
        "Vertical.TScrollbar",
        background=BG,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=T_MID,
        darkcolor=BG,
        lightcolor=BG,
    )


def build_header(parent):
    header = tk.Frame(parent, bg=HDR_BG)
    header.pack(fill="x")

    inner = tk.Frame(header, bg=HDR_BG)
    inner.pack(fill="both", expand=True, padx=20, pady=10)

    left = tk.Frame(inner, bg=HDR_BG)
    left.pack(side="left", anchor="w")

    try:
        if Image is not None and ImageTk is not None and os.path.exists(LOGO_PATH):
            image = Image.open(LOGO_PATH)
            image.thumbnail((460, 120))
            state["logo_ref"] = ImageTk.PhotoImage(image)
            tk.Label(left, image=state["logo_ref"], bg=HDR_BG).pack(
                anchor="w", padx=(5, 0), pady=(8, 8)
            )
        else:
            tk.Label(
                left,
                text="pypipman",
                bg=HDR_BG,
                fg=T_TITLE,
                font=("Helvetica", 24, "bold"),
            ).pack(anchor="w", padx=(5, 0), pady=(20, 0))
    except OSError:
        tk.Label(
            left,
            text="pypipman",
            bg=HDR_BG,
            fg=T_TITLE,
            font=("Helvetica", 24, "bold"),
        ).pack(anchor="w", padx=(5, 0), pady=(20, 0))

    buttons = tk.Frame(inner, bg=HDR_BG)
    buttons.pack(side="right")

    tk.Button(
        buttons,
        text="Export CSV",
        command=export_csv,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
    ).pack(side="right", padx=(8, 0))

    tk.Button(
        buttons,
        text="Export Report",
        command=export_report,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
    ).pack(side="right")


def run_analysis():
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


def build_upload_card(parent):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=200,
    )
    card.pack(fill="x", pady=(0, 8))
    card.pack_propagate(False)

    tk.Label(
        card,
        text="IMPORT",
        bg=CARD,
        fg=T_TITLE,
        font=("Helvetica", 13, "bold"),
    ).pack(pady=(20, 15))

    state["lbl_file"] = tk.Label(
        card,
        text="Select a Python/requirements file or a project folder",
        bg=CARD,
        fg=T_MID,
        font=("Helvetica", 10),
    )
    state["lbl_file"].pack(pady=(0, 14))

    buttons = tk.Frame(card, bg=CARD)
    buttons.pack()

    tk.Button(
        buttons,
        text="Analyze File",
        command=analyze_file_action,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=12,
        pady=10,
    ).pack(side="left", padx=8)

    tk.Button(
        buttons,
        text="Analyze Project",
        command=analyze_project_action,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=12,
        pady=10,
    ).pack(side="left", padx=8)

    state["btn_analyze"] = tk.Button(
        card,
        text="▶ Analyze",
        command=run_analysis,
        bg="#2E7D32",
        fg="white",
        activebackground="#388E3C",
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=12,
        pady=10,
        state="disabled",
    )
    state["btn_analyze"].pack(pady=(10, 0))


def build_metric_card(parent, title):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=90,
    )
    card.pack(side="left", expand=True, fill="x", padx=6)
    card.pack_propagate(False)

    inner = tk.Frame(card, bg=CARD)
    inner.pack(fill="both", expand=True, padx=14, pady=10)

    left = tk.Frame(inner, bg=CARD)
    left.pack(side="left", fill="both", expand=True)

    tk.Label(
        left,
        text=title,
        bg=CARD,
        fg=T_MAIN,
        font=("Helvetica", 11),
    ).pack(anchor="w", pady=(14, 0))

    right = tk.Frame(inner, bg=CARD)
    right.pack(side="right", fill="y")

    number = tk.Label(
        right,
        text="0",
        bg=CARD,
        fg=T_TITLE,
        font=("Helvetica", 24, "bold"),
    )
    number.pack(anchor="e", pady=(10, 0))

    return number


def build_metrics_row(parent):
    row1 = tk.Frame(parent, bg=BG)
    row1.pack(fill="x", pady=(0, 12))

    state["val_total"] = build_metric_card(row1, "Total")
    state["val_declared"] = build_metric_card(row1, "Declared")
    state["val_ghost"] = build_metric_card(row1, "Ghost")
    state["val_zombie"] = build_metric_card(row1, "Zombie")

    row2 = tk.Frame(parent, bg=BG)
    row2.pack(fill="x", pady=(0, 12))

    state["val_missing"] = build_metric_card(row2, "Missing")
    state["val_unused"] = build_metric_card(row2, "Unused")


def build_filters(parent):
    area = tk.Frame(parent, bg=BG, height=56)
    area.pack(fill="x")
    area.pack_propagate(False)

    row = tk.Frame(area, bg=BG)
    row.pack(fill="both", expand=True, padx=16, pady=6)

    center = tk.Frame(row, bg=BG)
    center.pack(expand=True)

    definitions = [
        ("All (0)", "all"),
        ("Declared (0)", "declared"),
        ("Ghost (0)", "ghost"),
        ("Zombie (0)", "zombie"),
        ("Missing (0)", "missing"),
        ("Unused (0)", "unused"),
        ("Outdated (0)", "outdated"),
        ("Charts (0)", "charts"),
    ]

    for text, key in definitions:
        button = tk.Button(
            center,
            text=text,
            bg=BG,
            fg=T_MID,
            activebackground=BG,
            activeforeground=T_TITLE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Helvetica", 12),
            padx=14,
            pady=8,
            command=lambda c=key: apply_filter(c),
        )
        button.pack(side="left", padx=6)
        state["filter_buttons"][key] = button


def build_table_section(parent):
    panel = tk.Frame(parent, bg=BG)
    panel.pack(fill="both", expand=True)

    bar = tk.Frame(panel, bg=BG, height=55)
    bar.pack(fill="x")
    bar.pack_propagate(False)

    tk.Label(
        bar,
        text="Analysis Results",
        bg=BG,
        fg=T_TITLE,
        font=("Helvetica", 13, "bold"),
    ).pack(anchor="w", padx=14, pady=(10, 0))

    card = tk.Frame(
        panel,
        bg=BG,
        highlightbackground="#6A728A",
        highlightthickness=1,
        bd=0,
    )
    card.pack(fill="both", expand=True)

    build_filters(card)

    tk.Frame(card, bg="#6A728A", height=1).pack(fill="x")

    table_frame = tk.Frame(card, bg=BG)
    table_frame.pack(fill="both", expand=True)
    state["table_container"] = table_frame
    tk.Frame(table_frame, bg="#243A69", height=1).pack(fill="x", side="top")

    inner = tk.Frame(table_frame, bg=BG)
    inner.pack(fill="both", expand=True)

    columns = ("nome", "status")
    state["tree"] = ttk.Treeview(
        inner,
        columns=columns,
        show="headings",
        style="T.Treeview",
    )

    headings = {
        "nome": "DEPENDENCY",
        "status": "STATUS",
    }

    widths = {
        "nome": 420,
        "status": 180,
    }

    for col in columns:
        state["tree"].heading(col, text=headings[col], anchor="center")
        state["tree"].column(col, width=widths[col], anchor="center")

    state["tree"].tag_configure("r", background=BG, foreground=T_MAIN)

    scrollbar = ttk.Scrollbar(
        inner,
        orient="vertical",
        command=state["tree"].yview,
        style="Vertical.TScrollbar",
    )

    state["tree"].configure(yscrollcommand=scrollbar.set)
    state["tree"].pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    apply_filter("all")


def build_interface():
    root = state["root"]

    wrapper = tk.Frame(root, bg=BG)
    wrapper.pack(fill="both", expand=True)

    build_header(wrapper)

    body = tk.Frame(wrapper, bg=BG)
    body.pack(fill="both", expand=True, padx=20, pady=14)

    build_upload_card(body)
    build_metrics_row(body)
    build_table_section(body)


def update_chart():
    counters = calculate_counters(state["result"])

    categories = ["Declared", "Ghost", "Zombie", "Missing", "Unused"]
    values = [
        counters["declared"],
        counters["ghost"],
        counters["zombie"],
        counters["missing"],
        counters["unused"],
    ]
    colors = ["#4D59B1", "#57A7FF", "#CE73D7", "#FF6B6B", "#FFA64D"]

    if state["chart_canvas"] is not None:
        state["chart_canvas"].get_tk_widget().destroy()

    fig = Figure(figsize=(6, 3), dpi=100)
    fig.patch.set_facecolor(BG)

    ax = fig.add_subplot(111)
    ax.set_facecolor(BG)

    ax.barh(categories, values, color=colors, height=0.6)

    for i, v in enumerate(values):
        ax.text(v + 0.3, i, str(v), va="center", color=T_MAIN, fontsize=10)

    ax.tick_params(colors=T_MID, labelsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color(BORDER)
    ax.spines["left"].set_color(BORDER)
    ax.xaxis.set_visible(False)

    fig.tight_layout(pad=1.0)

    canvas = FigureCanvasTkAgg(fig, master=state["chart_frame"])
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)

    state["chart_canvas"] = canvas


def start_gui():
    """
    Initializes and runs the graphical interface.

    Configures the main window, styles, and GUI components.
    """
    state["root"] = tk.Tk()
    state["root"].title("pypipman")
    state["root"].geometry("1180x760")
    state["root"].minsize(980, 700)
    state["root"].configure(bg=BG)

    configure_style()
    build_interface()
    update_path_label()
    state["root"].mainloop()


if __name__ == "__main__":
    start_gui()
