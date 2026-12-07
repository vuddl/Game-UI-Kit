"""Shared fixtures for the core tests (slices 1-2). Gate tests do not use them."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "game-ui-kit" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


_TEST_FONTS = ("arial.ttf", "arialbd.ttf", "tahomabd.ttf", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf")


def _few_fonts() -> None:
    """The nearest-font choice (psd/fonts.choose) scores every installed font: ~35 s for a screen on
    a machine with 500 fonts. The tests choose among a few common ones (GUI_FONT_DIRS)."""
    import os
    import shutil
    import tempfile

    if os.environ.get("GUI_FONT_DIRS"):
        return
    here = Path(tempfile.gettempdir()) / "gui_test_fonts"
    here.mkdir(exist_ok=True)
    roots = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path("/usr/share/fonts/truetype/dejavu")]
    for name in _TEST_FONTS:
        src = next((r / name for r in roots if (r / name).is_file()), None)
        if src is not None and not (here / name).is_file():
            shutil.copyfile(src, here / name)
    os.environ["GUI_FONT_DIRS"] = str(here)


def pytest_configure(config):
    _few_fonts()
    config.addinivalue_line("markers", "photoshop: drives a real Photoshop; runs only when GUIKIT_PHOTOSHOP "
                                       "names an existing Photoshop.exe (opt-in: the suite never drives one on its own)")


def pytest_collection_modifyitems(config, items):
    import os

    exe = os.environ.get("GUIKIT_PHOTOSHOP", "")
    if exe and Path(exe).is_file():
        return
    skip = pytest.mark.skip(reason="cần Photoshop: đặt GUIKIT_PHOTOSHOP=<đường dẫn Photoshop.exe> để chạy")
    for item in items:
        if "photoshop" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def photoshop_exe():
    """The Photoshop.exe a `photoshop` test drives (GUIKIT_PHOTOSHOP)."""
    import os

    return Path(os.environ["GUIKIT_PHOTOSHOP"])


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
