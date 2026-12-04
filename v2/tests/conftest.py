"""Shared fixtures for the core tests (slices 1-2). Gate tests do not use them."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


@pytest.fixture
def home(tmp_path, monkeypatch):
    """An empty game-ui-kit home, so no test touches the real ~/.game-ui-kit."""
    h = tmp_path / "home"
    monkeypatch.setenv("GUI_KIT_HOME", str(h))
    return h


@pytest.fixture
def project(tmp_path):
    p = tmp_path / "game_project"
    (p / "Assets").mkdir(parents=True)
    (p / "Assets" / "readme.txt").write_text("nguồn", encoding="utf-8")
    return p


@pytest.fixture
def kit(home, project):
    from gui.kit import registry

    k, _ = registry.init_kit(project, canvas=[1080, 1920])
    return k
