import os
import tkinter as tk
from tkinter import ttk

from py_pip_man.gui.state import state
from py_pip_man.gui.constants import (
    BG,
    HDR_BG,
    CARD,
    PRI,
    PRI2,
    BORDER,
    T_TITLE,
    T_MAIN,
    T_MID,
    LOGO_PATH,
)
from py_pip_man.gui.actions import (
    analyze_file_action,
    analyze_project_action,
    run_analysis,
    apply_filter,
    export_csv,
    export_report,
)

try:
    from PIL import Image, ImageTk
except ModuleNotFoundError:
    Image = None
    ImageTk = None


def add_button_hover(button, normal_bg, hover_bg):
    """
    Adds hover effects to a button widget.

    Changes the button background color when the mouse enters or leaves,
    provided the button is not disabled.
    """
    def on_enter(event):
        if str(button["state"]) != "disabled":
            button.config(bg=hover_bg)

    def on_leave(event):
        if str(button["state"]) != "disabled":
            button.config(bg=normal_bg)

    button.bind("<Enter>", on_enter)
    button.bind("<Leave>", on_leave)


def build_standard_button(parent, text, command):
    """
    Creates and returns a styled standard button.

    Applies consistent styling and hover behavior to buttons used
    throughout the interface.
    """
    button = tk.Button(
        parent,
        text=text,
        command=command,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="raised",
        bd=2,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
        width=16,
    )
    add_button_hover(button, PRI, PRI2)
    return button


def build_header(parent):
    """
    Builds the header section of the interface.

    Displays the application logo or title and includes action buttons
    for exporting CSV and PDF reports.
    """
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

    btn_export_report = build_standard_button(
        buttons,
        "Export Report",
        export_report,
    )
    btn_export_report.pack(side="right", padx=(8, 0))

    btn_export_csv = build_standard_button(
        buttons,
        "Export CSV",
        export_csv,
    )
    btn_export_csv.pack(side="right", padx=(8, 0))


def build_upload_card(parent):
    """
    Builds the upload card section.

    Provides controls for selecting a file or project and initiating
    the analysis process.
    """
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=220,
    )
    card.pack(fill="x", pady=(0, 14))
    card.pack_propagate(False)

    tk.Label(
        card,
        text="IMPORT",
        bg=CARD,
        fg=T_TITLE,
        font=("Helvetica", 13, "bold"),
    ).pack(pady=(20, 12))

    state["lbl_file"] = tk.Label(
        card,
        text="Select a Python/requirements file or a project folder",
        bg=CARD,
        fg=T_MID,
        font=("Helvetica", 10),
    )
    state["lbl_file"].pack(pady=(0, 16))

    buttons = tk.Frame(card, bg=CARD)
    buttons.pack(pady=(0, 14))

    btn_file = build_standard_button(
        buttons,
        "Analyze File",
        analyze_file_action,
    )
    btn_file.pack(side="left", padx=8)

    btn_project = build_standard_button(
        buttons,
        "Analyze Project",
        analyze_project_action,
    )
    btn_project.pack(side="left", padx=8)

    state["btn_analyze"] = tk.Button(
        card,
        text="Analyze",
        command=run_analysis,
        bg="#2B356B",
        fg="#C7D0F5",
        activebackground="#2B356B",
        activeforeground="#C7D0F5",
        disabledforeground="#C7D0F5",
        relief="raised",
        bd=2,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
        width=16,
        state="disabled",
    )
    state["btn_analyze"].pack(pady=(4, 20))

    add_button_hover(state["btn_analyze"], PRI, PRI2)


def build_metric_card(parent, title):
    """
    Creates a metric card widget.

    Displays a title and a numeric value that can be updated dynamically
    based on analysis results.
    """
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
    """
    Builds the rows of metric cards.

    Organizes and initializes all metric indicators used to display
    analysis counters.
    """
    row1 = tk.Frame(parent, bg=BG)
    row1.pack(fill="x", pady=(0, 12))

    row2 = tk.Frame(parent, bg=BG)
    row2.pack(fill="x", pady=(0, 12))

    mapping = [
        ("val_total", "Total", row1),
        ("val_declared", "Declared", row1),
        ("val_ghost", "Ghost", row1),
        ("val_zombie", "Zombie", row1),
        ("val_missing", "Missing", row2),
        ("val_unused", "Unused", row2),
    ]

    for key, label, parent_row in mapping:
        state[key] = build_metric_card(parent_row, label)

def build_filters(parent):
    """
    Builds the filter buttons section.

    Creates buttons for each filter category and stores references
    for dynamic updates and interactions.
    """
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
    """
    Builds the table section for displaying analysis results.

    Includes filter controls, a Treeview widget for listing dependencies,
    and a scrollbar for navigation.
    """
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

    columns = ("name", "status", "size", "age")
    state["tree"] = ttk.Treeview(
        inner,
        columns=columns,
        show="headings",
        style="T.Treeview",
    )

    headings = {
        "name": "DEPENDENCY",
        "status": "STATUS",
        "size": "SIZE (KB)",
        "age": "AGE (DAYS)",
    }

    widths = {
        "name": 420,
        "status": 180,
        "size": 120,
        "age": 120,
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
    """
    Builds the complete graphical interface.

    Assembles all main sections, including header, upload card,
    metric cards, and results table.
    """
    root = state["root"]

    wrapper = tk.Frame(root, bg=BG)
    wrapper.pack(fill="both", expand=True)

    build_header(wrapper)

    body = tk.Frame(wrapper, bg=BG)
    body.pack(fill="both", expand=True, padx=20, pady=14)

    build_upload_card(body)
    build_metrics_row(body)
    build_table_section(body)