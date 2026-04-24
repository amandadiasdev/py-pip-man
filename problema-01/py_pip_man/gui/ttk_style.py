from tkinter import ttk

from py_pip_man.gui.constants import (
    BG,
    HDR_BG,
    HDR_T_MID,
    TAB_ON,
    T_MAIN,
    T_MID,
    T_TITLE,
    FONT,
)

def configure_style():
    """
    Configures the visual style of ttk widgets used in the application.

    Sets a custom theme and applies consistent styling to Treeview and
    Scrollbar components, including colors, fonts, and layout behavior.
    """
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
        font=(FONT, 11),
    )

    style.configure(
        "T.Treeview.Heading",
        background=HDR_BG,
        foreground=HDR_T_MID,
        font=(FONT, 10, "bold"),
        relief="flat",
        borderwidth=0,
    )

    style.map(
        "T.Treeview",
        background=[("selected", TAB_ON)],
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
