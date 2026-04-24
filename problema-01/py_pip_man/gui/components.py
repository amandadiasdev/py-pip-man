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

"""
GUI layout builder for the pypipman interface.

Assembles all visual sections of the main window: header, upload card,
metrics strip, filter tabs, and the dependency table. Each `build_*`
function receives a Tkinter parent widget and appends its section to it.
Stateful widgets (labels, buttons, tree) are stored in `state` so that
action modules can update them after analysis runs.
"""


def add_button_hover(button, normal_bg, hover_bg):
    def on_enter(event):
        if str(button["state"]) != "disabled":
            button.config(bg=hover_bg)

    def on_leave(event):
        if str(button["state"]) != "disabled":
            button.config(bg=normal_bg)

    button.bind("<Enter>", on_enter)
    button.bind("<Leave>", on_leave)


def build_standard_button(parent, text, command):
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
        font=("FONT", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
        width=16,
    )
    add_button_hover(button, PRI, PRI2)
    return button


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
                font=("FONT", 24, "bold"),
            ).pack(anchor="w", padx=(5, 0), pady=(20, 0))
    except OSError:
        tk.Label(
            left,
            text="pypipman",
            bg=HDR_BG,
            fg=T_TITLE,
            font=("FONT", 24, "bold"),
        ).pack(anchor="w", padx=(5, 0), pady=(20, 0))

    buttons = tk.Frame(inner, bg=HDR_BG)
    buttons.pack(side="right")

    build_standard_button(
        buttons,
        "Export Report",
        export_report,
    ).pack(side="right", padx=(8, 0))

    build_standard_button(
        buttons,
        "Export CSV",
        export_csv,
    ).pack(side="right", padx=(8, 0))


def build_upload_card(parent):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=220,
    )
    card.pack(fill="x", pady=(0, 10))
    card.pack_propagate(False)

    tk.Label(
        card,
        text="IMPORT",
        bg=CARD,
        fg=T_TITLE,
        font=("FONT", 15, "bold"),
    ).pack(pady=(8, 4))

    state["lbl_file"] = tk.Label(
        card,
        text="Select a Python/requirements file or a project folder",
        bg=CARD,
        fg=T_MID,
        font=("FONT", 10),
    )
    state["lbl_file"].pack(pady=(0, 6))

    buttons = tk.Frame(card, bg=CARD)
    buttons.pack(pady=(0, 6))

    build_standard_button(
        buttons,
        "Analyze File",
        analyze_file_action,
    ).pack(side="left", padx=10)

    build_standard_button(
        buttons,
        "Analyze Project",
        analyze_project_action,
    ).pack(side="left", padx=10)

    ignore_frame = tk.Frame(card, bg=CARD)
    ignore_frame.pack(pady=(2, 4))

    tk.Label(
        ignore_frame,
        text="Ignored folders (e.g.: tests, docs, .venv):",
        bg=CARD,
        fg=T_MID,
        font=("FONT", 10),
    ).pack(pady=(0, 4))

    entry_box = tk.Frame(
        ignore_frame,
        bg=BORDER,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
    )
    entry_box.pack()

    entry_ignore = tk.Entry(
        entry_box,
        width=44,
        font=("FONT", 11),
        relief="flat",
        bd=0,
        highlightthickness=0,
        justify="left",
    )
    entry_ignore.pack(ipady=6, ipadx=8, padx=1, pady=1)
    entry_ignore.insert(0, "tests, docs, .venv")

    state["entry_ignore"] = entry_ignore

    state["btn_analyze"] = build_standard_button(
        card,
        "Analyze",
        run_analysis,
    )
    state["btn_analyze"].config(state="disabled")
    state["btn_analyze"].pack(pady=(2, 8))


def build_metric_card(parent, title):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=50,
    )
    card.pack(side="left", expand=True, fill="x", padx=6)
    card.pack_propagate(False)

    inner = tk.Frame(card, bg=CARD)
    inner.pack(fill="both", expand=True, padx=10, pady=4)

    left = tk.Frame(inner, bg=CARD)
    left.pack(side="left", fill="both", expand=True)

    tk.Label(
        left,
        text=title,
        bg=CARD,
        fg=T_MAIN,
        font=("FONT", 10),
    ).pack(anchor="w", pady=(6, 0))

    right = tk.Frame(inner, bg=CARD)
    right.pack(side="right", fill="y")

    number = tk.Label(
        right,
        text="0",
        bg=CARD,
        fg=T_TITLE,
        font=("FONT", 16, "bold"),
    )
    number.pack(anchor="e", pady=(4, 0))

    return number


def build_metrics_row(parent):
    row = tk.Frame(parent, bg=BG)
    row.pack(fill="x", pady=(4, 8))

    mapping = [
        ("val_declared", "Declared"),
        ("val_ghost", "Ghost"),
        ("val_zombie", "Zombie"),
        ("val_missing", "Missing"),
        ("val_unused", "Unused"),
    ]

    for key, label in mapping:
        state[key] = build_metric_card(row, label)


def build_filters(parent):
    area = tk.Frame(parent, bg=BG, height=56)
    area.pack(fill="x")
    area.pack_propagate(False)

    row = tk.Frame(area, bg=BG)
    row.pack(fill="both", expand=True, padx=16, pady=6)

    center = tk.Frame(row, bg=BG)
    center.pack(expand=True)

    definitions = [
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
            font=("FONT", 12),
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
        font=("FONT", 13, "bold"),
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

    columns = ("name", "status", "size_kb", "age_days")
    state["tree"] = ttk.Treeview(
        inner,
        columns=columns,
        show="headings",
        style="T.Treeview",
    )

    headings = {
        "name": "DEPENDENCY",
        "status": "STATUS",
        "size_kb": "SIZE (KB)",
        "age_days": "AGE (DAYS)",
    }

    widths = {
        "name": 420,
        "status": 180,
        "size_kb": 120,
        "age_days": 120,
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
    body.pack(fill="both", expand=True, padx=20, pady=6)

    build_upload_card(body)
    build_metrics_row(body)
    build_table_section(body)
