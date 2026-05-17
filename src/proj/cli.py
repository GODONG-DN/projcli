"""proj CLI — terminal project manager."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from proj.index import (
    add_project,
    list_projects,
    refresh_git_status,
    remove_project,
    scan_dirs,
)

app = typer.Typer(
    name="proj",
    help="Terminal project manager — find, open, and check all your projects",
    no_args_is_help=True,
)

console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"[bold]proj[/] version [cyan]{__import__('proj').__version__}[/]")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(False, "--version", "-v", callback=_version_callback, is_eager=True),
) -> None:
    pass


@app.command()
def ls(
    dirty: bool = typer.Option(False, "--dirty", "-d", help="Show only projects with uncommitted changes"),
    refresh: bool = typer.Option(False, "--refresh", "-r", help="Refresh git status before listing"),
) -> None:
    """List all your projects."""
    if refresh:
        with console.status("[bold]Checking git status...[/]"):
            refresh_git_status()

    projects = list_projects()
    if dirty:
        projects = [p for p in projects if p.get("dirty")]

    if not projects:
        console.print("[dim]No projects yet. Run: proj scan[/]")
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("Name", style="cyan")
    table.add_column("Lang")
    table.add_column("Branch")
    table.add_column("Status")
    table.add_column("Last")

    for p in projects:
        name = p["name"]
        lang = p.get("language", "?")
        branch = p.get("branch", "")
        status = p.get("status", "?")

        if status == "clean":
            status_disp = "[green]clean[/]"
        elif status == "!":
            status_disp = "[red]![/]"
        else:
            status_disp = f"[yellow]{status}[/]"

        table.add_row(name, lang, branch, status_disp, p.get("added", ""))

    console.print(f"\n[bold]{len(projects)} projects[/]")
    console.print(table)
    console.print()


@app.command()
def add(
    path: str = typer.Argument(".", help="Path to project directory"),
) -> None:
    """Register a project."""
    entry = add_project(path)
    if entry is None:
        console.print(f"[yellow]Could not add:[/] {path}")
    else:
        console.print(f"[green]Added[/] [bold]{entry['name']}[/] — {entry.get('language', '?')}")


@app.command()
def rm(
    name: str = typer.Argument(..., help="Project name to remove"),
) -> None:
    """Remove a project from the list."""
    if remove_project(name):
        console.print(f"[green]Removed[/] {name}")
    else:
        console.print(f"[yellow]Not found:[/] {name}")


@app.command()
def scan(
    path: str = typer.Option(None, "--path", "-p", help="Root directory to scan for git repos"),
) -> None:
    """Scan directories for git repos and index them."""
    roots = [path] if path else None
    with console.status("[bold]Scanning for git repos...[/]"):
        added = scan_dirs(roots)
    console.print(f"[green]{added} new project(s) found[/]")


@app.command()
def open(
    name: str = typer.Argument(None, help="Project name (fuzzy search if omitted)"),
) -> None:
    """Open a project in your terminal or IDE."""
    projects = list_projects()
    if not projects:
        console.print("[dim]No projects. Run: proj scan[/]")
        return

    if name:
        matches = [p for p in projects if name.lower() in p["name"].lower()]
        if not matches:
            console.print(f"[yellow]No match for:[/] {name}")
            return
        target = matches[0] if len(matches) == 1 else None
        if target is None and len(matches) > 1:
            console.print("[yellow]Multiple matches:[/]")
            for m in matches:
                console.print(f"  {m['name']} — {m['path']}")
            return
    else:
        console.print("[dim]Usage: proj open <name>[/]")
        return

    _open_in_shell(target["path"])


def _open_in_shell(path: str) -> None:
    """Open a path in a new terminal or reveal in explorer."""
    console.print(f"[bold]{path}[/]")
    if sys.platform == "win32":
        subprocess.run(["explorer", path], check=False)
    elif sys.platform == "darwin":
        subprocess.run(["open", path], check=False)
    else:
        subprocess.run(["xdg-open", path], check=False)


@app.command()
def status() -> None:
    """Show a git status summary of all projects."""
    with console.status("[bold]Checking git status...[/]"):
        refresh_git_status()

    projects = list_projects()
    clean = sum(1 for p in projects if p.get("status") == "clean")
    dirty = sum(1 for p in projects if p.get("status") not in ("clean", "!"))

    console.print()
    console.print(f"  [green]{clean} clean[/]  [yellow]{dirty} dirty[/]  [dim]{len(projects)} total[/]")

    dirty_projects = [p for p in projects if p.get("status") not in ("clean", "!")]
    if dirty_projects:
        console.print()
        for p in dirty_projects:
            console.print(f"  [cyan]{p['name']}[/] — [yellow]{p.get('status', '?')}[/] on [dim]{p.get('branch', '?')}[/]")
    console.print()


@app.command()
def tui() -> None:
    """Launch the interactive project browser."""
    try:
        from proj.tui import run_tui
        run_tui()
    except ImportError:
        console.print("[red]textual not installed.[/] Run: pip install projcli[tui]")


if __name__ == "__main__":
    app()
