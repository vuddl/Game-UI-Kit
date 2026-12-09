"""The installed font that looks most like a text on the approved demo (user 06/12).

When the kit has no font of its own, ordinary text must still be live text in the PSD: the font
whose drawing of the same words overlaps the demo's ink the most is used, and the choice is
recorded with its score in the report. The user does not choose or review fonts (06/12: "bạn sẽ tự
chọn thông minh"). Only lettering the plan marks as such (decorated, effects that layer effects cannot rebuild)
is an image instead (role `lettering`, a Smart Object).

Score: the demo's ink (pixels near the text colour inside the text box) and the candidate's ink
(the words drawn black on white), each cropped to its own ink box and resized to the demo's,
compared by intersection over union. Fonts that cannot be read, collections (.ttc) and fonts whose
PostScript name cannot be read (Photoshop needs it) are left out.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

DRAW_PX = 96


def installed() -> list[Path]:
    """The machine's fonts that Photoshop sees: the Windows and the user's font folders, or the
    folders listed in GUI_FONT_DIRS (os.pathsep-separated) when it is set (the tests keep a few)."""
    if os.environ.get("GUI_FONT_DIRS"):
        dirs = [Path(d) for d in os.environ["GUI_FONT_DIRS"].split(os.pathsep) if d]
    else:
        dirs = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"]
        if os.environ.get("LOCALAPPDATA"):
            dirs.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts")
    out = []
    for d in dirs:
        if d.is_dir():
            out += sorted(p for p in d.iterdir() if p.suffix.lower() in (".ttf", ".otf"))
    return out


def demo_ink(crop: np.ndarray, color: list[int] | None) -> np.ndarray | None:
    """Bool mask of the text's ink in an RGB crop of the demo."""
    rgb = crop[..., :3].astype(np.float32)
    if color:
        dist = np.sqrt(((rgb - np.asarray(color, np.float32)) ** 2).sum(-1))
        mask = dist < 70
    else:
        ground = np.median(rgb.reshape(-1, 3), axis=0)
        mask = np.sqrt(((rgb - ground) ** 2).sum(-1)) > 90
    return _cut(mask)


def _cut(mask: np.ndarray) -> np.ndarray | None:
    ys, xs = np.nonzero(mask)
    if len(xs) < 20:
        return None
    return mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


@lru_cache(maxsize=4096)
def _drawn(path: str, text: str) -> np.ndarray | None:
    try:
        font = ImageFont.truetype(path, DRAW_PX)
        x0, y0, x1, y1 = font.getbbox(text)
    except (OSError, ValueError):
        return None
    if x1 <= x0 or y1 <= y0:
        return None
    img = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8), 255)
    ImageDraw.Draw(img).text((4 - x0, 4 - y0), text, font=font, fill=0)
    return _cut(np.asarray(img) < 128)


EDGE_SCALE = 0.03         # mean outline distance (share of the height) that scales the score by exp(-1)
ASPECT_SCALE = 0.15       # log width/height ratio difference that scales the score by exp(-1)


def _shape(mine: np.ndarray, ink: np.ndarray) -> float:
    """How alike two ink masks are in form: overlap x outline closeness x proportions. Comparing the
    outline catches what overlap alone misses (round stroke ends against square ones)."""
    from scipy import ndimage

    h, w = ink.shape
    aspect = abs(np.log((mine.shape[1] / mine.shape[0]) / (w / h)))
    a = np.asarray(Image.fromarray(mine.astype(np.uint8) * 255).resize((w, h), Image.BILINEAR)) > 127
    union = np.logical_or(a, ink).sum()
    if not union or not a.any():
        return 0.0
    iou = np.logical_and(a, ink).sum() / union
    ea, eb = a & ~ndimage.binary_erosion(a), ink & ~ndimage.binary_erosion(ink)
    if not ea.any() or not eb.any():
        return 0.0
    near = (ndimage.distance_transform_edt(~eb)[ea].mean() + ndimage.distance_transform_edt(~ea)[eb].mean()) / 2 / h
    return float(iou * np.exp(-near / EDGE_SCALE) * np.exp(-aspect / ASPECT_SCALE))


def _letters(ink: np.ndarray) -> list[np.ndarray]:
    from scipy import ndimage

    lab, _ = ndimage.label(ink)
    parts = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        m = lab[sl] == i + 1
        if m.sum() > 30:
            parts.append((sl[1].start, m))
    return [m for _, m in sorted(parts, key=lambda r: r[0])]


@lru_cache(maxsize=65536)
def _glyph(path: str, ch: str) -> np.ndarray | None:
    try:
        font = ImageFont.truetype(path, DRAW_PX)
        x0, y0, x1, y1 = font.getbbox(ch)
    except (OSError, ValueError):
        return None
    if x1 <= x0 or y1 <= y0:
        return None
    img = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8), 255)
    ImageDraw.Draw(img).text((4 - x0, 4 - y0), ch, font=font, fill=0)
    return _cut(np.asarray(img) < 128)


def score(ink: np.ndarray, path: str | Path, text: str) -> float:
    """Letter by letter when the demo's letters stand apart (one ink piece per letter): the form of
    each glyph decides, not the word's width or tracking. Otherwise the whole word."""
    chars = [c for c in text if not c.isspace()]
    parts = _letters(ink)
    if len(parts) == len(chars):
        glyphs = [_glyph(str(path), c) for c in chars]
        if any(g is None for g in glyphs):
            return 0.0
        return float(np.mean([_shape(g, m) for g, m in zip(glyphs, parts)]))
    mine = _drawn(str(path), text)
    return 0.0 if mine is None else _shape(mine, ink)


TRIAL_PENALTY = 0.03      # a trial/demo font often lacks glyphs and cannot ship: only when clearly better
# AS94 Shop 07/12: Panton-Trial drew "$" as a small "TRIAL FONT" stamp and still scored best for "$0.49";
# a trial/demo font is taken only when no other font is installed.
OWN_FONT_MARGIN = 0.08    # a text leaves the screen's shared font only when its own best is this much better


def _usable(p: Path) -> float:
    n = p.stem.lower()
    return TRIAL_PENALTY if ("trial" in n or "demo" in n) else 0.0


def choose(texts: list[dict], candidates: list[Path], postscript) -> dict[str, dict]:
    """The fonts of one screen, chosen without asking (user 06/12): {text name: {"file", "postscript",
    "score", "shared"}}.

    texts: [{"name", "text", "crop" (RGB array of the demo inside the text box), "color", "style"}]; texts with
    the same `style` (colour, stroke, size band) get one font
    One font is shared by the screen: the one with the best mean score over its texts (a screen's
    texts are almost always one family). A text keeps its own best font only when that is
    OWN_FONT_MARGIN better than the shared one. Trial/demo fonts are left out while any other font
    is installed (and lose TRIAL_PENALTY when only they are). A font whose
    PostScript name cannot be read is never chosen."""
    inks = {}
    for t in texts:
        ink = demo_ink(t["crop"], t.get("color"))
        if ink is not None and t["text"].strip():
            inks[t["name"]] = (ink, t["text"].strip())
    if not inks:
        return {}
    usable = [p for p in candidates if postscript(p)]
    usable = [p for p in usable if not _usable(p)] or usable
    table = {p: {n: score(ink, p, words) - _usable(p) for n, (ink, words) in inks.items()} for p in usable}
    if not table:
        return {}
    shared = max(table, key=lambda p: sum(table[p].values()) / len(inks))
    # one font per text STYLE (user 08/12: two identical badges "+25%" / "+50%" came out in Ebrima and Malgun
    # Gothic): texts with the same `style` key are chosen together, on their mean score
    style_of = {t["name"]: t.get("style") for t in texts}
    members: dict = {}
    for n in inks:
        members.setdefault(style_of.get(n) or ("_own", n), []).append(n)
    out = {}
    for names in members.values():
        def mean(p):
            return sum(table[p][n] for n in names) / len(names)
        own = max(table, key=mean)
        pick = own if mean(own) - mean(shared) >= OWN_FONT_MARGIN else shared
        for n in names:
            out[n] = {"file": str(pick), "postscript": postscript(pick), "score": round(table[pick][n] + _usable(pick), 3),
                      "shared": pick == shared, **({"style_group": len(names)} if len(names) > 1 else {})}
    return out
