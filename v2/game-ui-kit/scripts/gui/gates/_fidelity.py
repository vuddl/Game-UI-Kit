"""Fidelity metric shared by every gate that compares a PSD / assembled screen
with the approved demo: psd.fidelity_component (pair), the delivery gates
(_psd_delivery._measure_fidelity) and composite.region_fidelity.

M1 - decided by the user on 04/12/2026 (rebuild/inventory/5-quyet-dinh.md,
"Quyết định đo và chặn"), calibrated on real AS94 / AS39 / colleague / AS98 PSDs:

  alignment   the demo is searched around the component box: translation up to
              ±4% of the component's sides, scale 0.95 / 0.975 / 1 / 1.025 / 1.05,
              best normalised cross-correlation (cv2 TM_CCOEFF_NORMED) on luma at
              full resolution; the demo patch found is resized back to the box.
  similarity  both crops are capped to 512 px on the long side (INTER_AREA),
              Gaussian-blurred with sigma 1.5, then halved (INTER_AREA; when the
              short side is < 28 px the blurred crop is used as is); SSIM of the
              luma (0.299 R + 0.587 G + 0.114 B, window 7, data_range 255).
  colour      mean CIEDE2000 between the SAME aligned, blurred pair (before halving).
  verdict     block  SSIM < 0.80 or ΔE00 > 10
              review SSIM < 0.95 or ΔE00 > 5
              pass   otherwise.
  text        a component that is mostly text (visible type layers cover > 50% of
              its box) is never blocked by SSIM: it blocks only when ΔE00 > 10 or
              when OCR reads another content in the demo (OCR is required for a
              text component). When OCR cannot read the demo the text rule does
              not apply and the component is graded like any other (fail-safe).
  small       components < 0.1% of the canvas are not measured (they still
              receive the structural / cut-edge blockers).

M2 - decided by the user on 04/12/2026: a screen redrawn on purpose (e.g. the AS98
pixel-art screens) is declared in the export brief (briefs/export.json):
  "fidelity_mode": "redraw"                        whole brief, or
  "fidelity_mode": {"<layout or screen>": "redraw"}, or
  sources[i].fidelity_mode = "redraw"              for that source's layout/screen.
In redraw mode the block floor is SSIM < 0.45 or ΔE00 > 25; review stays SSIM < 0.95
or ΔE00 > 5. Structural errors and CUT_EDGE block in every mode (callers add them
as blockers). The mode used is written in details (fidelity_mode, its source).
A mode written anywhere else (psd_report, params) is not read: those are written
by the agent, the brief by the user.

Not decided by the user (chưa được người dùng chốt, M7): the OCR comparison
(alphanumeric characters as a multiset, case-insensitive; match when >= 80% of
the characters of one reading (demo / candidate) are in the other, or both
readings are >= 80% inside the type layers' text; a candidate or demo that OCR
cannot read leaves the component "unverified", graded by SSIM; OCR confidence 0.6), the
70% "type layer inside the component" rule, the OCR margin (4% of the box, >= 6 px).
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Any

import numpy as np

STATUS = "M1/M2 decided by the user 04/12/2026"

M1 = {
    "max_side": 512,
    "blur_sigma": 1.5,
    "halve_min_side": 28,
    "shift_frac": 0.04,
    "scales": (0.95, 0.975, 1.0, 1.025, 1.05),
    "floor": 0.80,
    "review_below": 0.95,
    "delta_e_block": 10.0,
    "delta_e_review": 5.0,
    "text_cover": 0.5,
    "min_canvas_frac": 0.001,
}
REDRAW = {"floor": 0.45, "delta_e_block": 25.0, "review_below": 0.95, "delta_e_review": 5.0}

# chưa chốt (M7)
TEXT_INSIDE = 0.7
OCR_MIN_CONF = 0.6
OCR_MARGIN_FRAC = 0.04
OCR_MARGIN_MIN = 6
# AS94 Shop 07/12: stylised lettering with a stroke is misread ("SHOP" -> "0", "+50%" -> "60%"). A reading
# is proof of ANOTHER text only when it has at least OCR_OTHER_MIN characters and is less than
# OCR_OTHER_RATIO alike (difflib) to the type layers' text; a shorter or closer misreading proves nothing.
OCR_OTHER_MIN = 3
OCR_OTHER_RATIO = 0.5


# ---------------------------------------------------------------------------
# thresholds and mode
# ---------------------------------------------------------------------------
def thresholds(mode: str = "standard", params: dict | None = None) -> dict:
    """Thresholds of a mode. params may set floor / review_below / delta_e_block /
    delta_e_review (standard) and redraw_floor / redraw_delta_e_block (redraw)."""
    params = params or {}
    th = {"mode": mode,
          "floor": float(params.get("floor", M1["floor"])),
          "review_below": float(params.get("review_below", M1["review_below"])),
          "delta_e_block": float(params.get("delta_e_block", M1["delta_e_block"])),
          "delta_e_review": float(params.get("delta_e_review", M1["delta_e_review"]))}
    if mode == "redraw":
        th["floor"] = float(params.get("redraw_floor", REDRAW["floor"]))
        th["delta_e_block"] = float(params.get("redraw_delta_e_block", REDRAW["delta_e_block"]))
    return th


def _match(key: str, layout: str | None) -> bool:
    if not layout:
        return False
    k, lay = str(key).lower(), str(layout).lower()
    return k == lay or lay.startswith(k + "__")


def fidelity_mode(brief: Any, layout: str | None) -> tuple[str, str]:
    """(mode, source) for a layout from the export brief (M2). Standard when the
    brief says nothing for it."""
    if not isinstance(brief, dict):
        return "standard", "default (no brief)"
    fm = brief.get("fidelity_mode")
    if isinstance(fm, str):
        return ("redraw" if fm.strip().lower() == "redraw" else "standard"), "brief.fidelity_mode"
    if isinstance(fm, dict):
        for k, v in fm.items():
            if _match(k, layout):
                return ("redraw" if str(v).strip().lower() == "redraw" else "standard"), f"brief.fidelity_mode.{k}"
    for i, s in enumerate(brief.get("sources") or []):
        if isinstance(s, dict) and s.get("fidelity_mode") and (
                _match(s.get("layout") or "", layout) or _match(s.get("screen") or "", layout)):
            v = str(s["fidelity_mode"]).strip().lower()
            return ("redraw" if v == "redraw" else "standard"), f"brief.sources[{i}].fidelity_mode"
    return "standard", "default (brief declares no fidelity_mode for this layout)"


# ---------------------------------------------------------------------------
# measurement
# ---------------------------------------------------------------------------
def _luma(x: np.ndarray) -> np.ndarray:
    return (x[..., 0] * 0.299 + x[..., 1] * 0.587 + x[..., 2] * 0.114).astype(np.float32)


def _rs(x: np.ndarray, w: int, h: int) -> np.ndarray:
    import cv2

    return cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA if w < x.shape[1] else cv2.INTER_LINEAR)


def _ssim(a: np.ndarray, b: np.ndarray, mask: np.ndarray | None = None) -> float:
    """SSIM of two luma images; with `mask` (bool, same size) the mean of the SSIM map over it."""
    from skimage.metrics import structural_similarity

    h, w = a.shape[:2]
    win = min(7, h, w)
    win -= (win % 2 == 0)
    if win < 3:
        d = np.abs(a - b)
        return float(1.0 - (d[mask].mean() if mask is not None and mask.any() else d.mean()) / 255.0)
    if mask is None:
        return float(structural_similarity(a, b, data_range=255, win_size=win))
    _, full = structural_similarity(a, b, data_range=255, win_size=win, full=True)
    return float(full[mask].mean()) if mask.any() else float(full.mean())


def _mask_rs(mask: np.ndarray, w: int, h: int) -> np.ndarray:
    import cv2

    return cv2.resize(mask.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) >= 0.5


def scores(demo: np.ndarray, cand: np.ndarray, mask: np.ndarray | None = None) -> dict:
    """M1 scores of two same-size float32 RGB crops (demo patch, candidate).
    `mask` (bool, crop size, optional): only these pixels count (the SSIM map and the ΔE00 are
    averaged over them; the blur and the windows still see the whole crop). None: every pixel,
    as M1 was decided."""
    import cv2
    from skimage.color import deltaE_ciede2000, rgb2lab

    h, w = cand.shape[:2]
    k = min(1.0, M1["max_side"] / max(h, w))
    a, b = demo, cand
    if k < 1:
        W, H = max(7, round(w * k)), max(7, round(h * k))
        a, b = _rs(a, W, H), _rs(b, W, H)
        if mask is not None:
            mask = _mask_rs(mask, W, H)
    h, w = b.shape[:2]
    ab = cv2.GaussianBlur(a, (0, 0), M1["blur_sigma"])
    bb = cv2.GaussianBlur(b, (0, 0), M1["blur_sigma"])
    if min(h, w) >= M1["halve_min_side"]:
        s = _ssim(_luma(_rs(ab, w // 2, h // 2)), _luma(_rs(bb, w // 2, h // 2)),
                  None if mask is None else _mask_rs(mask, w // 2, h // 2))
    else:
        s = _ssim(_luma(ab), _luma(bb), mask)
    de = deltaE_ciede2000(rgb2lab(np.clip(ab, 0, 255) / 255.0), rgb2lab(np.clip(bb, 0, 255) / 255.0))
    if mask is not None and mask.any():
        de = de[mask]
    return {"ssim": float(s), "delta_e": float(de.mean()), "delta_e_p90": float(np.percentile(de, 90))}


class Pair:
    """Demo / candidate images of one comparison (same size), float32, with the
    demo padded (edge replicate) once for the alignment search."""

    def __init__(self, demo: np.ndarray, cand: np.ndarray):
        import cv2

        self.D = np.ascontiguousarray(demo[..., :3]).astype(np.float32)
        self.C = np.ascontiguousarray(cand[..., :3]).astype(np.float32)
        h, w = self.C.shape[:2]
        self.pad = int(math.ceil(M1["shift_frac"] * max(h, w) * 1.1)) + max(h, w) // 20 + 4
        self.Dp = cv2.copyMakeBorder(self.D, self.pad, self.pad, self.pad, self.pad, cv2.BORDER_REPLICATE)

    def align(self, box) -> tuple[np.ndarray, list]:
        """Demo patch matching the candidate crop at `box` (resized to it) and
        [dx, dy, scale, ncc]."""
        import cv2

        x0, y0, x1, y1 = box
        P = self.pad
        q = self.C[y0:y1, x0:x1]
        h, w = q.shape[:2]
        ql = _luma(q)
        same = self.Dp[y0 + P:y1 + P, x0 + P:x1 + P]
        if ql.std() < 1.0:
            return same, [0.0, 0.0, 1.0, None]
        best = None
        cx, cy = (x0 + x1) / 2 + P, (y0 + y1) / 2 + P
        for s in M1["scales"]:
            sw, sh = max(3, round(w * s)), max(3, round(h * s))
            mx, my = min(P - 1, math.ceil(M1["shift_frac"] * w)), min(P - 1, math.ceil(M1["shift_frac"] * h))
            qs = _rs(ql, sw, sh)
            rx0, ry0 = max(0, round(cx - sw / 2) - mx), max(0, round(cy - sh / 2) - my)
            reg = _luma(self.Dp[ry0:ry0 + sh + 2 * my, rx0:rx0 + sw + 2 * mx])
            if reg.shape[0] < sh or reg.shape[1] < sw:
                continue
            r = np.nan_to_num(cv2.matchTemplate(reg, qs, cv2.TM_CCOEFF_NORMED), nan=-1)
            _, mv, _, ml = cv2.minMaxLoc(r)
            if best is None or mv > best[0]:
                best = (mv, s, rx0 + ml[0], ry0 + ml[1], sw, sh)
        if best is None:
            return same, [0.0, 0.0, 1.0, None]
        mv, s, px, py, sw, sh = best
        patch = _rs(self.Dp[py:py + sh, px:px + sw], w, h)
        return patch, [round(px - P - (x0 - (sw - w) / 2), 1), round(py - P - (y0 - (sh - h) / 2), 1), s,
                       round(float(mv), 3)]

    def measure(self, box, align: bool = True, mask: np.ndarray | None = None) -> dict:
        x0, y0, x1, y1 = box
        q = self.C[y0:y1, x0:x1]
        if align:
            patch, al = self.align(box)
        else:
            patch, al = self.D[y0:y1, x0:x1], [0.0, 0.0, 1.0, None]
        out = scores(patch, q, mask)
        out["align"] = al
        out["_patch"] = patch
        return out


def clip_box(b, w: int, h: int) -> list[int]:
    return [max(0, int(b[0])), max(0, int(b[1])), min(w, int(b[2])), min(h, int(b[3]))]


def measure_components(demo: np.ndarray, cand: np.ndarray, boxes: dict,
                       min_canvas_frac: float | None = None, masks: dict | None = None) -> tuple[dict, list]:
    """M1 per component: {name: {ssim, delta_e, delta_e_p90, align, box}}, and the
    names skipped (< min_canvas_frac of the canvas, or < 3 px). `masks` ({name: callable(box) ->
    bool mask over the clipped box}): only those pixels count (live text left out, 06/12)."""
    pair = Pair(demo, cand)
    h, w = pair.C.shape[:2]
    frac = M1["min_canvas_frac"] if min_canvas_frac is None else min_canvas_frac
    out, skipped = {}, []
    for name, b in boxes.items():
        x0, y0, x1, y1 = clip_box(b, w, h)
        if x1 - x0 < 3 or y1 - y0 < 3 or (x1 - x0) * (y1 - y0) < frac * w * h:
            skipped.append(name)
            continue
        mk = masks.get(name)((x0, y0, x1, y1)) if masks and masks.get(name) else None
        m = pair.measure((x0, y0, x1, y1), mask=mk if mk is not None and mk.any() and not mk.all() else None)
        m.pop("_patch", None)
        m["box"] = [x0, y0, x1, y1]
        out[name] = m
    return out, skipped


def measure_screen(demo: np.ndarray, cand: np.ndarray) -> dict:
    """M1 scores on the whole image (no alignment search)."""
    m = scores(np.asarray(demo[..., :3], np.float32), np.asarray(cand[..., :3], np.float32))
    return {k: round(v, 4) for k, v in m.items()}


# ---------------------------------------------------------------------------
# text components (OCR required)
# ---------------------------------------------------------------------------
def text_components(doc, boxes: dict, cover: float | None = None) -> dict:
    """Components mostly text: visible type layers (>= 70% of their bbox inside
    the component) cover > `cover` of the component box. {name: {cover, texts}}."""
    from ._psd_doc import area, inter

    cover = M1["text_cover"] if cover is None else cover
    types = [x for x in doc.layers if x.kind == "type" and x.visible and x.opacity > 0 and area(x.bbox) > 0]
    out = {}
    for name, b in boxes.items():
        b = tuple(int(v) for v in b)
        ba = area(b)
        if ba <= 0:
            continue
        mask = np.zeros((b[3] - b[1], b[2] - b[0]), bool)
        texts = []
        for x in types:
            ib = inter(x.bbox, b)
            if area(ib) < TEXT_INSIDE * area(x.bbox):
                continue
            mask[ib[1] - b[1]:ib[3] - b[1], ib[0] - b[0]:ib[2] - b[0]] = True
            try:
                t = x.layer.text
            except Exception:
                t = None
            texts.append((x.bbox[1], x.bbox[0], str(t or "")))
        c = float(mask.mean())
        if c > cover:
            out[name] = {"cover": round(c, 3), "texts": [t for _, _, t in sorted(texts)]}
    return out


_ALNUM = re.compile(r"[0-9a-z]")


# Letters the OCR confuses on game lettering are read as one (AS94 Shop 07/12: "Gold II" read "Gold 1 11").
_CONFUSED = str.maketrans({"i": "1", "l": "1", "|": "1", "o": "0"})


def _chars(s: str) -> Counter:
    return Counter(_ALNUM.findall(unicodedata.normalize("NFKC", str(s)).casefold().translate(_CONFUSED)))


def _inside(a: Counter, b: Counter, share: float = 0.8) -> bool:
    """At least `share` of the characters of reading a are in b (multiset)."""
    n = sum(a.values())
    return n > 0 and sum((a & b).values()) / n >= share


def _ocr(arr: np.ndarray) -> list[str] | None:
    from ._sprite_util import ocr_text

    rgba = np.ascontiguousarray(np.dstack([np.clip(arr, 0, 255).astype(np.uint8),
                                           np.full(arr.shape[:2], 255, np.uint8)]))
    for _ in range(2):
        try:
            return [h["text"] for h in ocr_text(rgba, min_conf=OCR_MIN_CONF)]
        except Exception:
            continue
    return None


def ocr_check(demo: np.ndarray, cand: np.ndarray, box, typed: list[str]) -> dict:
    """OCR the demo at the component (with a margin) and compare its content
    with the type layers' text and with the candidate's own reading.
    status: match | mismatch | unverified (demo or candidate unreadable, engine
    failed, or a misreading that proves no other text: the text rule then does
    not apply and the component is shown, not blocked)."""
    h, w = cand.shape[:2]
    x0, y0, x1, y1 = box
    m = max(OCR_MARGIN_MIN, int(math.ceil(OCR_MARGIN_FRAC * max(x1 - x0, y1 - y0))))
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(w, x1 + m), min(h, y1 + m)
    d = _ocr(np.asarray(demo[Y0:Y1, X0:X1, :3]))
    c = _ocr(np.asarray(cand[Y0:Y1, X0:X1, :3]))
    rec = {"demo_read": None if d is None else " ".join(d), "psd_read": None if c is None else " ".join(c),
           "typed": " ".join(typed)}
    dc = _chars(rec["demo_read"] or "")
    if d is None or not dc:
        rec["status"] = "unverified"
        return rec
    pc, tc = _chars(rec["psd_read"] or ""), _chars(rec["typed"])
    if not pc:
        # the candidate itself cannot be read: nothing proves it shows the text
        rec["status"] = "unverified"
        return rec
    # OCR often reads only part of stylised lettering ("OMPLE ETED" for
    # "1 / 26 COMPLETED"): one reading (mostly) inside the other is the same
    # content; two readings that both belong to the type layers' text too.
    if _inside(dc, pc) or _inside(pc, dc) or (_inside(dc, tc) and _inside(pc, tc)):
        rec["status"] = "match"
        return rec
    ps, ts = _alnum(rec["psd_read"]), _alnum(rec["typed"])
    demo_agrees = _inside(dc, tc) or _inside(tc, dc)
    if tc and _inside(tc, pc):
        # the OCR reads this lettering whole on the PSD: it is trusted on the demo as well (a "PAWS" layer)
        rec["status"] = "match" if demo_agrees else "mismatch"
    elif _other(ps, ts) and not _inside(pc, tc):
        rec["status"] = "mismatch"                                 # the PSD shows another text than its layer
    elif demo_agrees and not _other(ps, ts, need_len=False):
        rec["status"] = "match"                                    # the demo reads the layer's text; the PSD near it
    else:
        rec["status"] = "unverified"                               # misread lettering: shown, never blocked
    return rec


def _alnum(s: str | None) -> str:
    return "".join(_ALNUM.findall(unicodedata.normalize("NFKC", str(s or "")).casefold().translate(_CONFUSED)))


def _other(read: str, typed: str, need_len: bool = True) -> bool:
    """`read` is proof of another text than `typed` (see OCR_OTHER_MIN / OCR_OTHER_RATIO)."""
    from difflib import SequenceMatcher

    if not typed or (need_len and len(read) < OCR_OTHER_MIN):
        return False
    return SequenceMatcher(None, read, typed).ratio() < OCR_OTHER_RATIO


# ---------------------------------------------------------------------------
# verdicts
# ---------------------------------------------------------------------------
def judge(m: dict | None, th: dict, text: dict | None = None) -> tuple[str, list[str], bool]:
    """(verdict, reasons, metric_blocked) for one measured component (no
    structural blockers here: callers add those)."""
    if m is None:
        return "pass", [], False
    s, de = m["ssim"], m["delta_e"]
    tag = f" [{th['mode']}]" if th.get("mode") == "redraw" else ""
    ocr = (text or {}).get("ocr") or {}
    is_text = bool(text)
    block, review = [], []
    if is_text and ocr.get("status") == "mismatch":
        block.append(f"OCR_TEXT_MISMATCH: demo reads {ocr.get('demo_read')!r}, PSD text {ocr.get('typed')!r}"
                     f" / reads {ocr.get('psd_read')!r}")
    if is_text:
        # A component that is mostly live text (user 06/12: the font is chosen by the script, not
        # approved): its content decides (OCR); pixels that differ by the font are shown, never blocked.
        if not block:
            if s < th["review_below"] or de > th["delta_e_review"]:
                review.append(f"text component (OCR {ocr.get('status')}): SSIM {s:.4f}, ΔE00 {de:.2f} "
                              f"(font chosen by the script) does not block")
            if ocr.get("status") != "match":
                review.append(f"text component: OCR {ocr.get('status')} (read {ocr.get('psd_read')!r})")
        return ("block", block, True) if block else (("review", review, False) if review else ("pass", [], False))
    if de > th["delta_e_block"]:
        block.append(f"ΔE00 {de:.2f} > {th['delta_e_block']}{tag}")
    if s < th["floor"]:
        block.append(f"SSIM {s:.4f} < floor {th['floor']}{tag}")
    if block:
        return "block", block, True
    if s < th["review_below"] and not review:
        review.append(f"SSIM {s:.4f} < {th['review_below']}")
    if de > th["delta_e_review"]:
        review.append(f"ΔE00 {de:.2f} > {th['delta_e_review']}")
    if review:
        return "review", review, False
    return "pass", [], False


def live_text_masks(doc, boxes: dict, pad: int = 4) -> dict:
    """{component: mask(box)}: the component's pixels outside every visible type layer (grown by
    `pad` for stroke and shadow). Live text is drawn in a font the script chose (user 06/12): a
    component is not judged on the text over it, as composite.region_fidelity does for sprites.
    Components that are mostly text get no mask: OCR judges them."""
    types = [tuple(int(v) for v in x.bbox) for x in doc.layers if x.kind == "type" and x.visible and x.opacity > 0]
    if not types:
        return {}
    mostly = set(text_components(doc, boxes))

    def make(name):
        def mask(box):
            x0, y0, x1, y1 = box
            m = np.ones((y1 - y0, x1 - x0), bool)
            for bx0, by0, bx1, by1 in types:
                ax0, ay0, ax1, ay1 = max(x0, bx0 - pad), max(y0, by0 - pad), min(x1, bx1 + pad), min(y1, by1 + pad)
                if ax1 > ax0 and ay1 > ay0:
                    m[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = False
            return m
        return mask

    return {n: make(n) for n in boxes if n not in mostly}


def evaluate(demo: np.ndarray, cand: np.ndarray, boxes: dict, doc=None) -> dict:
    """Everything M1 needs for a set of components, in one place:
    measures (measure_components), skipped (< 0.1% canvas), texts (components
    mostly text in `doc`, the built PSD whose canvas is the image, each with its
    OCR record). Without a doc of the image's size no component counts as text
    (the SSIM rule applies: fail-safe)."""
    masks = None
    if doc is not None and (doc.height, doc.width) == tuple(cand.shape[:2]):
        masks = live_text_masks(doc, boxes)
    measures, skipped = measure_components(demo, cand, boxes, masks=masks)
    texts: dict = {}
    if doc is not None and (doc.height, doc.width) == tuple(cand.shape[:2]):
        texts = {n: t for n, t in text_components(doc, {n: m["box"] for n, m in measures.items()}).items()}
        for n, t in texts.items():
            t["ocr"] = ocr_check(demo, cand, measures[n]["box"], t["texts"])
    return {"measures": measures, "skipped": skipped, "texts": texts}


def public_measures(measures: dict) -> dict:
    """Rounded numbers for details / reports."""
    return {n: {"ssim": round(m["ssim"], 4), "delta_e": round(m["delta_e"], 2),
                "delta_e_p90": round(m["delta_e_p90"], 2), "align": m["align"]} for n, m in measures.items()}


def describe(th: dict, source: str) -> dict:
    return {"metric": "M1: SSIM luma after alignment (±4%, scale 0.95-1.05, NCC), cap 512 px, "
                      "Gaussian σ1.5, half resolution; + mean ΔE00 on the aligned blurred pair",
            "status": STATUS, "fidelity_mode": th["mode"], "fidelity_mode_source": source,
            "thresholds": {k: v for k, v in th.items() if k not in ("mode", "source")},
            "text_rule": "type layers cover > 50%: SSIM never blocks; ΔE00 > delta_e_block or OCR mismatch blocks",
            "min_canvas_frac": M1["min_canvas_frac"]}
