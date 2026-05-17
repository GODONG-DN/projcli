"""proj TUI — interactive project browser."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, Label, ListItem, ListView, Static

from proj.index import list_projects, refresh_git_status


class ProjectScreen(Screen):
    BINDINGS = [
        Binding("enter", "open_project", "Open"),
        Binding("o", "open_project", "Open"),
        Binding("r", "refresh_status", "Refresh"),
        Binding("/", "focus_search", "Search"),
        Binding("a", "add_project", "Add"),
        Binding("d", "delete_project", "Delete"),
        Binding("q", "app.quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.projects = []
        self.selected_index = 0

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="left"):
                yield Input(placeholder="Search projects... (/ to focus)", id="search")
                yield ListView(id="project-list")
            with Vertical(id="right"):
                yield Static("", id="detail-panel")
        yield Footer()

    def on_mount(self) -> None:
        self._load_projects()

    def _load_projects(self) -> None:
        refresh_git_status()
        self.projects = list_projects()
        lv = self.query_one("#project-list", ListView)
        lv.clear()

        if not self.projects:
            lv.mount(ListItem(Label("[dim]No projects. Run proj scan.[/]")))
            return

        items = []
        for i, p in enumerate(self.projects):
            status = p.get("status", "?")
            if status == "clean":
                icon = "[green]•[/]"
            elif status == "!":
                icon = "[red]![/]"
            else:
                icon = "[yellow]○[/]"

            label = f"{icon} {p['name']}  [dim]{p.get('language', '?')} {p.get('branch', '')}[/]"
            items.append(ListItem(Label(label), id=f"p-{i}"))

        lv.mount(*items)
        if self.projects:
            self._show_detail(0)

    def _show_detail(self, index: int) -> None:
        if not self.projects or index >= len(self.projects):
            return

        self.selected_index = index
        p = self.projects[index]
        detail = self.query_one("#detail-panel", Static)

        remote = p.get("remote", "")
        if remote:
            remote_display = remote.replace("https://", "").replace(".git", "")
        else:
            remote_display = "[dim]no remote[/]"

        status = p.get("status", "?")
        if status == "clean":
            status_disp = "[green]clean[/]"
        elif status == "!":
            status_disp = "[red]not a git repo[/]"
        else:
            status_disp = f"[yellow]{status}[/]"

        lines = [
            f"[bold cyan]{p['name']}[/]",
            "",
            f"[dim]{remote_display}[/]",
            "",
            f"[bold]Path:[/] {p['path']}",
            f"[bold]Language:[/] {p.get('language', '?')}",
            f"[bold]Branch:[/] {p.get('branch', '')}",
            f"[bold]Status:[/] {status_disp}",
            f"[bold]Last modified:[/] {p.get('added', '')}",
            "",
            "[dim]Enter/o=Open  r=Refresh  d=Delete  /=Search  q=Quit[/]",
        ]

        detail.update("\n".join(lines))
        lv = self.query_one("#project-list", ListView)
        if lv.children and index < len(lv.children):
            lv.index = index

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.item and event.item.id and event.item.id.startswith("p-"):
            idx = int(event.item.id.replace("p-", ""))
            self._show_detail(idx)

    def on_input_changed(self, event: Input.Changed) -> None:
        query = event.value.strip().lower()
        lv = self.query_one("#project-list", ListView)
        lv.clear()

        all_projects = list_projects()
        if query:
            self.projects = [p for p in all_projects if query in p["name"].lower()]
        else:
            self.projects = all_projects

        items = []
        for i, p in enumerate(self.projects):
            status = p.get("status", "?")
            if status == "clean":
                icon = "[green]•[/]"
            elif status == "!":
                icon = "[red]![/]"
            else:
                icon = "[yellow]○[/]"
            label = f"{icon} {p['name']}  [dim]{p.get('language', '?')}[/]"
            items.append(ListItem(Label(label), id=f"p-{i}"))

        lv.mount(*items)
        if self.projects:
            self._show_detail(0)

    def action_open_project(self) -> None:
        if not self.projects:
            return
        p = self.projects[self.selected_index]
        path = Path(p["path"])
        if sys.platform == "win32":
            subprocess.Popen(["explorer", str(path)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
        self.notify(f"Opened {p['name']}")

    def action_refresh_status(self) -> None:
        self._load_projects()
        self.notify("Status refreshed")

    def action_focus_search(self) -> None:
        self.query_one("#search", Input).focus()

    def action_delete_project(self) -> None:
        if not self.projects:
            return
        from proj.index import remove_project
        p = self.projects[self.selected_index]
        remove_project(p["name"])
        self._load_projects()
        self.notify(f"Removed {p['name']}")

    def action_add_project(self) -> None:
        from proj.index import add_project
        path = Path.cwd()
        add_project(str(path))
        self._load_projects()
        self.notify(f"Added {path.name}")


class ProjTUI(App):
    TITLE = "proj"
    SUB_TITLE = "Terminal Project Manager"

    def on_mount(self) -> None:
        self.push_screen(ProjectScreen())


def run_tui() -> None:
    app = ProjTUI()
    app.run()
