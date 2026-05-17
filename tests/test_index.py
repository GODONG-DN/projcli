"""Tests for project index."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from proj import index as idx


class TestIndex:
    def test_add_and_list(self, tmp_path: Path):
        proj_dir = tmp_path / "test-proj"
        proj_dir.mkdir()
        (proj_dir / ".git").mkdir()
        (proj_dir / "pyproject.toml").write_text("")

        index_file = tmp_path / "projects.json"
        with patch.object(idx, "INDEX_FILE", index_file):
            entry = idx.add_project(str(proj_dir))
            assert entry is not None
            assert entry["name"] == "test-proj"
            assert entry["language"] == "Python"

            projects = idx.list_projects()
            assert len(projects) == 1

    def test_remove_project(self, tmp_path: Path):
        index_file = tmp_path / "projects.json"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        index_file.write_text(json.dumps(
            [{"name": "keep", "path": "/x"}, {"name": "remove", "path": "/y"}]
        ))

        with patch.object(idx, "INDEX_FILE", index_file):
            assert idx.remove_project("remove") is True
            assert idx.remove_project("not-there") is False
            projects = idx.list_projects()
            assert len(projects) == 1
            assert projects[0]["name"] == "keep"

    def test_guess_language_python(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text("")
        assert idx._guess_language(tmp_path) == "Python"

    def test_guess_language_rust(self, tmp_path: Path):
        (tmp_path / "Cargo.toml").write_text("")
        assert idx._guess_language(tmp_path) == "Rust"

    def test_guess_language_unknown(self, tmp_path: Path):
        assert idx._guess_language(tmp_path) in ("?", "other")
