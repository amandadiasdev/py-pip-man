from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from py_pip_man.gui.state import state
from py_pip_man.gui.services import calculate_counters
from py_pip_man.gui.constants import BG, T_MAIN, T_MID, BORDER
from py_pip_man.gui.constants import BG, T_MAIN, T_MID, BORDER, DEPENDENCY_TYPES


def update_chart():
    """
    Updates the chart displayed in the GUI based on the analysis results.

    Retrieves category counters from the analysis result, builds a horizontal
    bar chart using Matplotlib, and embeds it into the Tkinter interface.

    If a previous chart exists, it is removed before rendering the new one.
    """
    counters = calculate_counters(state["result"])

    categories = [label for _, _, label in DEPENDENCY_TYPES]
    values = [counters[status] for _, status, _ in DEPENDENCY_TYPES]

    colors = ["#4D59B1", "#57A7FF", "#CE73D7", "#FF6B6B", "#FFA64D", "#4ECB71"]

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
