from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

import readchar
import os

from prompt_toolkit import prompt
from prompt_toolkit.completion import PathCompleter

from py_pip_man.core.analyzers.coordinator import analyze_file, analyze_project
from py_pip_man.cli.utils import format_result, format_graph_summary

from py_pip_man.core.output.output_manager import export_results

console = Console()

settings = {
    "ignored_dirs": [],
    "output_format": "csv"
}


# ---------- INPUT (AUTOCOMPLETE) ----------

def input_path(message: str) -> str:
    return prompt(
        message,
        completer=PathCompleter(expanduser=True),
        complete_while_typing=True,
    )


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
    selected = 0

    while True:
        draw_menu(title, options, selected)
        key = readchar.readkey()

        if key == readchar.key.UP:
            selected = (selected - 1) % len(options)

        elif key == readchar.key.DOWN:
            selected = (selected + 1) % len(options)

        elif key == readchar.key.ENTER:
            return selected

        elif key == readchar.key.ESC:
            return None


# ---------- RESULT RENDERING ----------

def show_result(graph, result):
    formatted = format_result(result)
    graph_summary = format_graph_summary(graph)

    # Convert ANSI (click.style) → Rich-safe text
    content = Text.from_ansi(f"{formatted}\n\n{graph_summary}")

    console.print(
        Panel(
            content,
            title="[bold green]Analysis Result[/bold green]",
            border_style="green",
            expand=True
        )
    )

    console.input("\nPress ENTER to continue...")


# ---------- SETTINGS MENU ----------

def settings_menu():
    while True:
        options = [
            "Ignored Directories",
            "Default Output Format",
            "Back"
        ]

        choice = navigate(options, "SETTINGS")

        if choice is None or choice == 2:
            return

        elif choice == 0:
            console.clear()
            console.print("[bold]Current ignored directories:[/bold]")
            console.print(settings["ignored_dirs"])

            new_dir = console.input("\nAdd directory: ")
            if new_dir:
                settings["ignored_dirs"].append(new_dir)

        elif choice == 1:
            console.clear()
            console.print(f"[bold]Current format:[/bold] {settings['output_format']}")

            fmt = console.input("New format (text): ")
            if fmt:
                settings["output_format"] = fmt


# ---------- MAIN MENU ----------

def main_menu():
    while True:
        options = [
            "Import directory",
            "Import file",
            "Settings",
            "Exit"
        ]

        choice = navigate(options, "MAIN MENU")

        if choice is None or choice == 3:
            console.print("\n[bold red]Exiting...[/bold red]")
            break

        elif choice == 0:
            path = os.path.abspath(input_path("\nDirectory path: "))
            local_path = os.path.relpath(path)

            if not os.path.isdir(path):
                console.print("[red]Invalid directory.[/red]")
                continue

            with console.status("[cyan]Analyzing project...[/cyan]"):
                try:
                    graph, result = analyze_project(local_path)

                    if settings["output_format"]:
                        export_results(result, f"report", format_type=settings["output_format"])

                except Exception as e:
                    console.print(f"[red]Error:[/red] {e}")
                    continue

            show_result(graph, result)

        elif choice == 1:
            path = os.path.abspath(input_path("\nFile path: "))
            local_path = os.path.relpath(path)

            if not os.path.isfile(path):
                console.print("[red]Invalid file.[/red]")
                continue

            with console.status("[cyan]Analyzing file...[/cyan]"):
                try:
                    graph, result = analyze_file(local_path)

                    if settings["output_format"]:
                        export_results([result], f"report", format_type=settings["output_format"])
                except Exception as e:
                    console.print(f"[red]Error:[/red] {e}")
                    continue

            show_result(graph, result)

        elif choice == 2:
            settings_menu()


# ---------- ENTRYPOINT ----------

if __name__ == "__main__":
    main_menu()