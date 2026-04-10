import tkinter as tk
import platform

from py_pip_man.gui.state import state
from py_pip_man.gui.constants import BG
from py_pip_man.gui.ttk_style import configure_style
from py_pip_man.gui.components import build_interface
from py_pip_man.gui.actions import update_path_label

def start_gui():
    """
    Initializes and runs the graphical interface.

    Configures the main window, styles, and GUI components.
    """
    state["root"] = tk.Tk()
    state["root"].title("pypipman")

    if platform.system() == "Linux":
        state["root"].attributes("-zoomed", True)
    else:
        state["root"].state("zoomed")

    state["root"].geometry("1180x760")
    state["root"].minsize(980, 700)
    state["root"].configure(bg=BG)

    configure_style()
    build_interface()
    update_path_label()
    state["root"].mainloop()


if __name__ == "__main__":
    start_gui()

