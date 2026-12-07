"""User 07/12 (real run, Shop): with no font in the kit the assembled screen drew every live text in
Arial regular, so the sprites under the labels scored lower than they are. The assembly now draws
such a text in the installed font nearest the demo, chosen as the PSD chooses it (psd/fonts.choose)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from gui.layout import render as LR
from gui.layout import text as T

FONTS = Path(os.environ.get("GUI_FONT_DIRS", ""))


class _Kit:
    def __init__(self, root: Path):
        self.root = root

    def path(self, rel: str) -> Path:
        return self.root / rel


@pytest.mark.skipif(not (FONTS / "arialbd.ttf").is_file() or not (FONTS / "arial.ttf").is_file(),
                    reason="cần arial.ttf và arialbd.ttf")
def test_a_text_without_a_kit_font_is_drawn_in_the_font_nearest_the_demo(tmp_path):
    demo = Image.new("RGB", (400, 120), (30, 60, 120))
    ImageDraw.Draw(demo).text((40, 20), "SHOP NOW", font=ImageFont.truetype(str(FONTS / "arialbd.ttf"), 60),
                              fill=(255, 255, 255))
    doc = {"texts": [{"name": "text_1", "text": "SHOP NOW", "box": [30, 10, 340, 100], "style": {"color": "#FFFFFF"}}]}
    picks = LR.nearest_fonts(_Kit(tmp_path), doc, demo)
    assert Path(picks["text_1"]["file"]).name == "arialbd.ttf", picks

    _, info = T.draw((400, 120), "SHOP NOW", [30, 10, 340, 100], {"color": "#FFFFFF"}, None, "text_1",
                     picks["text_1"]["file"])
    assert (info["font"], info["font_source"], info["font_substitute"]) == ("arialbd.ttf", "nearest", True)


def test_a_kit_font_wins_over_the_nearest_one(tmp_path):
    (tmp_path / "fonts").mkdir()
    doc = {"texts": [{"name": "t", "text": "OK", "box": [0, 0, 40, 20], "style": {"font": "mine.ttf"}}]}
    (tmp_path / "fonts" / "mine.ttf").write_bytes(b"")
    assert LR.nearest_fonts(_Kit(tmp_path), doc, Image.new("RGB", (40, 20))) == {}


def test_a_trial_font_is_left_out_while_another_font_is_installed(monkeypatch):
    """AS94 Shop 07/12: Panton-Trial drew "$" as a small "TRIAL FONT" stamp and still scored best for
    "$0.49": the price on the first button read "|0.49"."""
    import numpy as np

    from gui.psd import fonts as F

    monkeypatch.setattr(F, "demo_ink", lambda crop, color: np.ones((10, 10), bool))
    monkeypatch.setattr(F, "score", lambda ink, p, text: 0.9 if "Trial" in str(p) else 0.5)
    texts = [{"name": "t", "text": "$0.49", "crop": None, "color": None}]
    trial, plain = Path("Panton-Trial-ExtraBold.ttf"), Path("Kanit-SemiBold.ttf")
    got = F.choose(texts, [trial, plain], lambda p: p.stem)
    assert got["t"]["file"] == str(plain)
    assert F.choose(texts, [trial], lambda p: p.stem)["t"]["file"] == str(trial)        # nothing else: still drawn
