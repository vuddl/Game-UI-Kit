"""Coverage of a component plan (review 4, B12): the visible UI of a target that no component and no
text of the plan claims. Used by data.component_plan (PLAN_COVERAGE_LOW).

What counts as UI, measured on the approved target:
- the target is shrunk (long side MEASURE_PX) and compared with a strongly smoothed copy of itself
  (median filter): a pixel that differs from its surroundings by more than `coverage_ui_delta`
  levels (largest channel) is "UI" (edges, icons, text, bars). Flat surfaces, soft gradients and the
  inside of large panels are not, so a panel planned as one box does not hide what sits on it;
- a pixel is claimed by the box of a component that is not a container, by a text box or a label
  box, and by the BORDER RING of a container (panel, frame, background_ui, tab: its outline and
  corners). The interior of a container is not claimed by the container: an icon, a bar or a line
  of text drawn inside a popup needs its own component or `texts` entry;
- a region of a container's inside that its placement declares `built_in` (user 07/12, Shop: the purple
  title band drawn in ONE sprite with the panel) is claimed by the container, like a label box;
- full-canvas backgrounds (backdrop, background_scene) claim nothing: they are what UI sits on.
- a texture spread EVENLY over the whole free inside of a container (stripes, a pattern) is the
  container's own surface and is claimed by it. Evenly: the cells of the inside hold about the same
  share of UI pixels. Elements left out of the plan (bars, a toggle, a button) also fill the inside,
  but in clumps: dense where an element sits, thin between. They are not a texture (AS94 Pause,
  05/12: a plan without its bars, toggle and Resume button passed at 97%).
- a popup's PARENT screen that is only a scene (thử AS94 05/12): the layout is named as parent_layout
  by a backdrop of the plan and its only components are full-canvas background_scene (and backdrop)
  boxes. Its "UI" pixels are the scene's own detail, which the scene sprite carries, so the scene
  claims them (scene_only_parent). The caller first reads the target with OCR: a parent that shows
  text has UI on it and is measured as usual (policy, unconfirmed).
- a placeholder of the plan (`placeholders`: a region drawn on the demo that is NOT exported, S5: an ad
  slot) claims its whole box: what is drawn inside it (the white plate, "MREC AD", "300 x 250 dp")
  needs no component and no `texts` entry.
coverage = claimed UI pixels / UI pixels. Measured, not perfect: one small icon left out rarely moves the
number enough, and on a container with an even texture what sits inside it cannot be told apart from the
texture; a missing title, bar, group of icons or a whole element is caught (policy, unconfirmed).
"""

from __future__ import annotations

from pathlib import Path

MEASURE_PX = 512
CONTAINERS = ("panel", "frame", "background_ui", "tab")
BACKGROUNDS = ("backdrop", "background_scene")
RING_RATIO = 0.12           # the border ring of a container: this share of its short side, at least RING_MIN_PX
RING_MIN_PX = 3
GROW_RATIO = 0.15           # a box also claims a margin of this share of its short side (shadow, glow, outline)
GRID = 8                    # a container's inside is cut in GRID x GRID cells ...
TEXTURE_CELL_SHARE = 0.01   # ... a cell with more UI pixels than this share holds something ...
TEXTURE_MIN_FREE = 16      # ... when at least this many cells are not claimed by anything else ...
TEXTURE_MIN_CELLS = 0.8     # ... and UI is left in at least this share of them ...
TEXTURE_MAX_CV = 0.4        # ... about EVENLY (std / mean of the cells' UI share), it is the container's texture


def _boxes(plan: dict, layout: str) -> tuple[list[list[float]], list[list[float]]]:
    """(boxes that claim their whole area, container boxes that claim their ring) of one layout."""
    full, rings = [], []
    for c in (plan.get("components") or {}).values():
        if not isinstance(c, dict):
            continue
        role = c.get("role")
        for p in c.get("placements") or []:
            if not isinstance(p, dict) or p.get("layout") != layout:
                continue
            b = p.get("box")
            if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)):
                continue
            if role in BACKGROUNDS:
                continue
            (rings if role in CONTAINERS else full).append([float(v) for v in b])
            if role in CONTAINERS:                          # user 07/12: a part merged into the container's own
                for m in p.get("built_in") or []:           # sprite (a title band) is claimed by it
                    mb = m.get("box") if isinstance(m, dict) else None
                    if isinstance(mb, list) and len(mb) == 4 and all(isinstance(v, (int, float)) for v in mb):
                        full.append([float(v) for v in mb])
            lb = p.get("label_box")
            if isinstance(lb, list) and len(lb) == 4 and all(isinstance(v, (int, float)) for v in lb):
                full.append([float(v) for v in lb])
            elif p.get("label") and role in CONTAINERS:
                full.append([float(v) for v in b])          # a labelled container: its label sits inside
    for t in plan.get("texts") or []:
        if isinstance(t, dict) and t.get("layout") == layout and isinstance(t.get("box"), list) and len(t["box"]) == 4:
            full.append([float(v) for v in t["box"]])
    full += placeholder_boxes(plan, layout)                 # S5: declared, shown to the user, not exported
    return full, rings


def placeholder_boxes(plan: dict, layout: str) -> list[list[float]]:
    """The boxes of the plan's placeholders on one layout (well-formed ones only)."""
    out = []
    for ph in plan.get("placeholders") or []:
        b = ph.get("box") if isinstance(ph, dict) and ph.get("layout") == layout else None
        if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in b):
            out.append([float(v) for v in b])
    return out


def _plain(text: str) -> str:
    """Upper case without accents (QUẢNG CÁO -> QUANG CAO), for the hint patterns."""
    import unicodedata

    flat = unicodedata.normalize("NFD", str(text).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in flat if not unicodedata.combining(c)).upper().strip()


def ad_hints(image_path: Path, patterns: list[str], declared: list[list[float]] | None = None) -> list[dict]:
    """S5, a HINT only: places of the target where OCR reads a line that looks like the caption of an ad
    slot ("MREC AD", "BANNER", "300 x 250 dp"; `patterns`: regular expressions matched on the line in
    upper case without accents, and on the same line without spaces). Lines close to each other are
    one hint. -> [{"words": [...], "text_box": [x, y, w, h], "box": [x, y, w, h] | None}], `box` being
    the flat plate around the text (the region within `FLAT_DELTA` levels of the colour around the
    text, when it is a filled rectangle smaller than the canvas). A hint whose text lies inside a box
    of `declared` (the placeholders the plan already has) is left out. Nothing is decided here: the
    model looks at the image, the user reads the plan page."""
    import re

    import numpy as np
    from PIL import Image

    from ._sprite_util import ocr_text

    rx = [re.compile(p) for p in patterns]
    with Image.open(image_path) as im:
        rgb = np.asarray(im.convert("RGB")).copy()
    H, W = rgb.shape[:2]
    rgba = np.dstack([rgb, np.full((H, W), 255, np.uint8)])
    lines = []
    for h in ocr_text(rgba, backgrounds=((0, 0, 0),)):
        text = _plain(h["text"])
        if any(r.search(text) or r.search(text.replace(" ", "")) for r in rx):
            lines.append((h["text"], [int(v) for v in h["box"]]))
    groups: list[dict] = []
    for text, (x0, y0, x1, y1) in sorted(lines, key=lambda r: (r[1][1], r[1][0])):
        for g in groups:                                    # the next line of the same caption
            gx0, gy0, gx1, gy1 = g["xyxy"]
            if x0 <= gx1 and x1 >= gx0 and y0 - gy1 <= 2 * max(y1 - y0, 8):
                g["words"].append(text)
                g["xyxy"] = [min(gx0, x0), min(gy0, y0), max(gx1, x1), max(gy1, y1)]
                break
        else:
            groups.append({"words": [text], "xyxy": [x0, y0, x1, y1]})
    out = []
    for g in groups:
        x0, y0, x1, y1 = g["xyxy"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if any(b[0] <= cx <= b[0] + b[2] and b[1] <= cy <= b[1] + b[3] for b in declared or []):
            continue
        out.append({"words": g["words"], "text_box": [x0, y0, x1 - x0 + 1, y1 - y0 + 1],
                    "box": _flat_plate(rgb, (x0, y0, x1, y1))})
    return out


FLAT_DELTA = 12             # a pixel belongs to the plate when no channel is further than this from its colour
FLAT_FILL = 0.85            # the plate fills at least this share of its bounding box (a rectangle, not a scene)
FLAT_MAX_CANVAS = 0.9       # ... and is smaller than this share of the canvas (else it is the screen itself)


def _flat_plate(rgb, xyxy) -> list[int] | None:
    """[x, y, w, h] of the flat rectangle a caption sits on, or None when there is none."""
    import numpy as np

    try:
        from scipy import ndimage
    except ImportError:
        return None
    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = xyxy
    m = max(4, (y1 - y0) // 2)
    a, b, c, d = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m + 1), min(H, y1 + m + 1)
    ring = np.ones((d - b, c - a), bool)
    ring[max(0, y0 - b):y1 + 1 - b, max(0, x0 - a):x1 + 1 - a] = False     # around the text, not the text
    if ring.sum() < 16:
        return None
    colour = np.median(rgb[b:d, a:c][ring], axis=0)
    near = (np.abs(rgb.astype(np.int16) - colour.astype(np.int16)).max(axis=2) <= FLAT_DELTA)
    near[max(0, y0):y1 + 1, max(0, x0):x1 + 1] = True                         # the letters do not cut the plate
    lab, _ = ndimage.label(near)
    seed = lab[min(H - 1, max(0, (y0 + y1) // 2)), min(W - 1, max(0, (x0 + x1) // 2))]
    if not seed:
        return None
    ys, xs = np.nonzero(lab == seed)
    bx0, by0, bx1, by1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
    if bw * bh > FLAT_MAX_CANVAS * W * H or len(xs) < FLAT_FILL * bw * bh:
        return None
    return [bx0, by0, bw, bh]


def scene_only_parent(plan: dict, layout: str, size) -> bool:
    """True when `layout` is the parent screen of a planned popup backdrop and nothing but
    full-canvas background_scene / backdrop boxes is planned on it (at least one scene)."""
    comps = [c for c in (plan.get("components") or {}).values() if isinstance(c, dict)]
    parents = {(c.get("master") or {}).get("parent_layout") for c in comps
               if c.get("role") == "backdrop" and isinstance(c.get("master"), dict)}
    if layout not in parents or not (isinstance(size, (list, tuple)) and len(size) == 2):
        return False
    here = [(c.get("role"), p.get("box")) for c in comps for p in c.get("placements") or []
            if isinstance(p, dict) and p.get("layout") == layout]
    full = [0, 0, int(size[0]), int(size[1])]
    return bool(here) and any(r == "background_scene" for r, _ in here) and all(
        r in BACKGROUNDS and isinstance(b, list) and [round(v) for v in b] == full for r, b in here)


def shows_text(image_path: Path) -> list[str]:
    """Words OCR reads on the target (the same reader and floors as the sprite text checks)."""
    import numpy as np
    from PIL import Image

    from ._sprite_util import ocr_text

    with Image.open(image_path) as im:
        rgba = np.asarray(im.convert("RGBA")).copy()
    return [h["text"] for h in ocr_text(rgba, backgrounds=((0, 0, 0),))]


def measure(image_path: Path, plan: dict, layout: str, ui_delta: float, scene_parent: bool = False) -> dict:
    """{"coverage", "ui_px", "uncovered_px", "largest_gap": [x, y, w, h] in target pixels or None}."""
    import numpy as np
    from PIL import Image, ImageFilter

    with Image.open(image_path) as im:
        rgb = im.convert("RGB")
        scale = min(1.0, MEASURE_PX / max(rgb.size))
        small = rgb.resize((max(1, round(rgb.width * scale)), max(1, round(rgb.height * scale))), Image.BILINEAR) \
            if scale < 1.0 else rgb.copy()
    k = max(3, (min(small.size) // 12) | 1)
    smooth = small.filter(ImageFilter.MedianFilter(min(k, 31)))
    a = np.asarray(small, dtype=np.int16)
    b = np.asarray(smooth, dtype=np.int16)
    ui = np.abs(a - b).max(axis=2) > ui_delta
    # thin isolated noise is not UI: keep pixels with at least two UI neighbours in a 3x3 window
    pad = np.pad(ui, 1)
    near = sum(pad[1 + dy:pad.shape[0] - 1 + dy, 1 + dx:pad.shape[1] - 1 + dx].astype(np.int8)
               for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    ui &= near >= 3
    claimed = np.zeros_like(ui)
    H, W = ui.shape
    full, rings = _boxes(plan, layout)
    if scene_parent:                                       # the scene sprite carries its own detail
        full.append([0.0, 0.0, small.width / scale, small.height / scale])

    def rect(box, grow: bool = False):
        x, y, w, h = (v * scale for v in box)
        if grow:                                           # a shadow or glow just outside the box is the element's
            m = max(2.0, GROW_RATIO * min(w, h))
            x, y, w, h = x - m, y - m, w + 2 * m, h + 2 * m
        return max(0, int(x)), max(0, int(y)), min(W, int(np.ceil(x + w))), min(H, int(np.ceil(y + h)))

    for box in rings:                                      # the outline of containers ...
        x0, y0, x1, y1 = rect(box)
        if x1 <= x0 or y1 <= y0:
            continue
        r = max(RING_MIN_PX, int(round(min(x1 - x0, y1 - y0) * RING_RATIO)))
        ring = np.ones((y1 - y0, x1 - x0), dtype=bool)
        if x1 - x0 > 2 * r and y1 - y0 > 2 * r:
            ring[r:-r, r:-r] = False
        claimed[y0:y1, x0:x1] |= ring
    for box in full:                                       # ... then everything planned on its own
        x0, y0, x1, y1 = rect(box, grow=True)
        claimed[y0:y1, x0:x1] = True
    for box in rings:                                      # a texture over the whole inside is the container's own
        x0, y0, x1, y1 = rect(box)
        if x1 - x0 < 2 * GRID or y1 - y0 < 2 * GRID:
            continue
        free = ~claimed[y0:y1, x0:x1]
        left = ui[y0:y1, x0:x1] & free
        ys = np.linspace(0, y1 - y0, GRID + 1).astype(int)
        xs = np.linspace(0, x1 - x0, GRID + 1).astype(int)
        cells = []                                         # only cells mostly not claimed by anything yet
        for i in range(GRID):
            for j in range(GRID):
                f = free[ys[i]:ys[i + 1], xs[j]:xs[j + 1]]
                if f.size and f.mean() >= 0.5:
                    cells.append(left[ys[i]:ys[i + 1], xs[j]:xs[j + 1]].sum() / f.sum())
        if len(cells) < TEXTURE_MIN_FREE:
            continue
        share = np.asarray(cells, dtype=np.float64)
        even = share.mean() > 0 and share.std() / share.mean() <= TEXTURE_MAX_CV
        if (share > TEXTURE_CELL_SHARE).sum() >= TEXTURE_MIN_CELLS * len(cells) and even:
            claimed[y0:y1, x0:x1] = True
    total = int(ui.sum())
    gap = ui & ~claimed
    out = {"coverage": 1.0 if total == 0 else round(1.0 - float(gap.sum()) / total, 4), "ui_px": total,
           "uncovered_px": int(gap.sum()), "largest_gap": None, "scene_only_parent": bool(scene_parent)}
    if gap.any():
        try:
            from scipy import ndimage

            lab, n = ndimage.label(ndimage.binary_dilation(gap, iterations=2))
            if n:
                sizes = ndimage.sum(gap, lab, range(1, n + 1))
                i = int(np.argmax(sizes)) + 1
                ys, xs = np.nonzero(lab == i)
                out["largest_gap"] = [round(xs.min() / scale), round(ys.min() / scale),
                                      round((xs.max() - xs.min() + 1) / scale), round((ys.max() - ys.min() + 1) / scale)]
        except ImportError:
            pass
    return out
