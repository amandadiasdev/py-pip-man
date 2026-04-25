from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

import os

from prompt_toolkit import prompt
from prompt_toolkit.completion import PathCompleter
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.application import Application
from prompt_toolkit.layout import Layout
from prompt_toolkit.layout.containers import Window

from py_pip_man.core.analyzers.coordinator import analyze_file, analyze_project
from py_pip_man.cli.utils import format_result, format_graph_summary

console = Console()

settings = {"ignored_dirs": [], "output_format": "csv"}


# ---------- INPUT (AUTOCOMPLETE) ----------


def input_path(message: str, only_directories: bool = False) -> str | None:
    bindings = KeyBindings()
    escaped = [False]

    @bindings.add("escape")
    def handle_escape(event):
        escaped[0] = True
        event.app.exit(result="")

    result = prompt(
        message,
        completer=PathCompleter(expanduser=True, only_directories=only_directories),
        complete_while_typing=True,
        key_bindings=bindings,
    )

    if escaped[0]:
        return None

    return result.strip() or None


# ---------- CORE UI HELPERS ----------


def draw_menu(title, options, selected):
    console.clear()

    table = Table.grid(padding=1)
    table.add_column()

    for i, option in enumerate(options):
        if i == selected:
            table.add_row(f"[black on cyan]> {option}[/]")
        else:
            table.add_row(f"  {option}")

    table.add_row("")
    table.add_row("[dim]↑ ↓ navigate • Enter select • Esc back[/dim]")

    console.print(Panel(table, title=title, border_style="cyan"))


def navigate(options, title):
    result = [None]
    selected = [0]

    bindings = KeyBindings()

    @bindings.add("up")
    def move_up(event):
        selected[0] = (selected[0] - 1) % len(options)
        draw_menu(title, options, selected[0])

    @bindings.add("down")
    def move_down(event):
        selected[0] = (selected[0] + 1) % len(options)
        draw_menu(title, options, selected[0])

    @bindings.add("enter")
    def confirm(event):
        result[0] = selected[0]
        event.app.exit()

    @bindings.add("escape")
    def go_back(event):
        result[0] = None
        event.app.exit()

    draw_menu(title, options, selected[0])

    app = Application(
        layout=Layout(Window()),
        key_bindings=bindings,
        full_screen=False,
    )
    app.run()

    return result[0]


# ---------- RESULT RENDERING ----------


def show_result(graph, result):
    formatted = format_result(result)
    graph_summary = format_graph_summary(graph)

    content = Text.from_ansi(f"{formatted}\n\n{graph_summary}")

    console.print(
        Panel(
            content,
            title="[bold green]Analysis Result[/bold green]",
            border_style="green",
            expand=True,
        )
    )

    console.input("\nPress ENTER to continue...")


# ---------- SETTINGS MENU ----------


def _prompt_with_esc(message: str) -> str | None:
    bindings = KeyBindings()
    escaped = [False]

    @bindings.add("escape")
    def _escape(event):
        escaped[0] = True
        event.app.exit(result="")

    result = prompt(message, key_bindings=bindings)
    return None if escaped[0] else result


def settings_menu():
    while True:
        options = ["Ignored Directories", "Default Output Format", "Back"]

        choice = navigate(options, "SETTINGS")

        if choice is None or choice == 2:
            return

        elif choice == 0:
            while True:
                console.clear()
                console.print("[bold]Current ignored directories:[/bold]")
                if settings["ignored_dirs"]:
                    for d in settings["ignored_dirs"]:
                        console.print(f"  • {d}")
                else:
                    console.print("[dim]  (none)[/dim]")

                new_dir = _prompt_with_esc("\nAdd directory (Esc to finish): ")

                if new_dir is None:
                    break

                if new_dir:
                    settings["ignored_dirs"].append(new_dir)

        elif choice == 1:
            console.clear()
            console.print(f"[bold]Current format:[/bold] {settings['output_format']}")

            fmt = _prompt_with_esc("New format (text): ")
            if fmt:
                settings["output_format"] = fmt


# ---------- MAIN MENU ----------


def main_menu():
    while True:
        choice = navigate(
            ["Import directory", "Import file", "Settings", "Exit"], "MAIN MENU"
        )

        if choice is None or choice == 3:
            console.print("\n[bold red]Exiting...[/bold red]")
            break

        elif choice == 0:
            raw = input_path("\nDirectory path: ", only_directories=True)
            if not raw:
                continue

            path = os.path.abspath(raw)

            if not os.path.exists(path):
                console.print(f"[red]Path not found:[/red] {path}")
                console.input("\nPress ENTER to continue...")
                continue

            if settings["ignored_dirs"]:
                ignored_str = ", ".join(settings["ignored_dirs"])
                console.print(f"[dim]Ignoring: {ignored_str}[/dim]")

            with console.status("[cyan]Analyzing project...[/cyan]"):
                try:
                    graph, result = analyze_project(
                        path,
                        ignored_paths=settings["ignored_dirs"],
                    )

                except Exception as e:
                    console.print(f"[red]Error:[/red] {e}")
                    console.input("\nPress ENTER to continue...")
                    continue

            show_result(graph, result)

        elif choice == 1:
            raw = input_path("\nFile path: ")
            if not raw:
                continue

            path = os.path.abspath(raw)

            if not os.path.exists(path):
                console.print(f"[red]Path not found:[/red] {path}")
                console.input("\nPress ENTER to continue...")
                continue

            if not os.path.isfile(path):
                console.print(f"[red]Not a file:[/red] {path}")
                console.input("\nPress ENTER to continue...")
                continue

            with console.status("[cyan]Analyzing file...[/cyan]"):
                try:
                    graph, result = analyze_file(path)
                except Exception as e:
                    console.print(f"[red]Error:[/red] {e}")
                    console.input("\nPress ENTER to continue...")
                    continue

            show_result(graph, result)
        elif choice == 2:
            settings_menu()


# ---------- ENTRYPOINT ----------

if __name__ == "__main__":
    main_menu()
