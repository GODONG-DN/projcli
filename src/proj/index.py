"""Project index — scan, store, and query local projects."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

APP_DIR = Path.home() / ".config" / "proj"
INDEX_FILE = APP_DIR / "projects.json"


def init() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    if not INDEX_FILE.exists():
        INDEX_FILE.write_text("[]", encoding="utf-8")


def _load() -> list[dict]:
    init()
    return json.loads(INDEX_FILE.read_text(encoding="utf-8"))


def _save(data: list[dict]) -> None:
    init()
    INDEX_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def add_project(path: str) -> dict | None:
    p = Path(path).resolve()
    if not p.exists():
        return None

    entry = _scan_dir(p)
    if entry is None:
        return None

    projects = _load()
    names = {e["name"] for e in projects}
    if entry["name"] in names:
        return None

    projects.append(entry)
    projects.sort(key=lambda x: x["name"])
    _save(projects)
    return entry


def remove_project(name: str) -> bool:
    projects = _load()
    new_list = [p for p in projects if p["name"] != name]
    if len(new_list) == len(projects):
        return False
    _save(new_list)
    return True


def list_projects() -> list[dict]:
    return _load()


def scan_dirs(roots: list[str] | None = None) -> int:
    """Scan directories for git repos and add them."""
    if roots is None:
        home = str(Path.home())
        roots = [home, os.path.join(home, "Projects"), os.path.join(home, "workspace")]

    added = 0
    for root in roots:
        for entry in Path(root).rglob(".git"):
            if entry.is_dir():
                parent = entry.parent
                entry = _scan_dir(parent)
                if entry:
                    projects = _load()
                    names = {e["name"] for e in projects}
                    if entry["name"] not in names:
                        projects.append(entry)
                        added += 1

    projects = _load()
    projects.sort(key=lambda x: x["name"])
    _save(projects)
    return added


def refresh_git_status() -> None:
    """Update git status for all indexed projects."""
    projects = _load()
    for p in projects:
        p["status"] = _git_status(p["path"])
        p["branch"] = _git_branch(p["path"])
        p["dirty"] = _git_dirty(p["path"])
    _save(projects)


def _scan_dir(path: Path) -> dict | None:
    name = path.name
    language = _guess_language(path)
    git_remote = _git_remote(path)

    return {
        "name": name,
        "path": str(path),
        "language": language,
        "remote": git_remote,
        "branch": _git_branch(path),
        "status": _git_status(path),
        "dirty": _git_dirty(path),
        "added": _format_time(path),
    }


def _git_remote(path: Path) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(path), "remote", "get-url", "origin"],
            capture_output=True, text=True,
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def _git_branch(path: Path) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(path), "branch", "--show-current"],
            capture_output=True, text=True,
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def _git_status(path: Path) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(path), "status", "--porcelain"],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            return "!"
        out = r.stdout.strip()
        if not out:
            return "clean"

        staged = sum(1 for line in out.split("\n") if line and line[0] != " " and line[1] != "?")
        unstaged = sum(1 for line in out.split("\n") if line and line[0] == " " and line[1] != "?")
        untracked = sum(1 for line in out.split("\n") if line.startswith("??"))

        parts = []
        if staged:
            parts.append(f"{staged}S")
        if unstaged:
            parts.append(f"{unstaged}M")
        if untracked:
            parts.append(f"{untracked}U")
        return "/".join(parts) if parts else "clean"
    except Exception:
        return "!"


def _git_dirty(path: Path) -> bool:
    return _git_status(path) != "clean"


def _guess_language(path: Path) -> str:
    indicators = {
        "package.json": "JS/TS",
        "tsconfig.json": "TypeScript",
        "Cargo.toml": "Rust",
        "go.mod": "Go",
        "pyproject.toml": "Python",
        "setup.py": "Python",
        "requirements.txt": "Python",
        "Gemfile": "Ruby",
        "pom.xml": "Java",
        "build.gradle": "Java/Kotlin",
        "CMakeLists.txt": "C/C++",
        "Makefile": "C/C++",
        "Dockerfile": "Docker",
        "composer.json": "PHP",
    }
    for filename, lang in indicators.items():
        if (path / filename).exists():
            return lang
    return "?" if list(path.glob("*.py")) or list(path.glob("*.js")) else "other"


def _format_time(path: Path) -> str:
    import datetime
    ts = path.stat().st_mtime
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
