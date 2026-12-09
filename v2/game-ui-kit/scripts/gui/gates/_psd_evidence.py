"""Evidence helpers for PSD fidelity / editability and delivery reports.

Reads report JSON written by the export pipeline and pulls out the *measured*
numbers (component SSIM, edit-trial deltas, file hashes). Self-declared flags
(`verified`, `structure_verified`, `fidelity_verified`, `editability_verified`,
`threshold_95_met`, `quality_required`, `visual_reviewed`, a trial's own `ok`)
are never read as proof; they are only listed back in details so a reviewer
can see them.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np

SELF_DECLARED = ("verified", "structure_verified", "fidelity_verified", "editability_verified",
                 "threshold_95_met", "quality_required", "reopened", "visual_reviewed_all",
                 "visual_reviewed", "reviewed", "qa_passed", "passed", "ok")

# M1 (user, 04/12/2026): SSIM luma aligned + mean ΔE00, see _fidelity.
FIDELITY_DEFAULTS = {"floor": 0.80, "review_below": 0.95, "delta_e_block": 10.0, "delta_e_review": 5.0}
EDIT_DEFAULTS = {"min_region_delta_e": 10.0}                   # SX-117 / SX-133


def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def public_items(d: dict):
    return [(k, v) for k, v in d.items() if not str(k).startswith("_")]


def declared_flags(obj: Any, prefix: str = "") -> dict:
    """Collect self-declared flags (for details only)."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in SELF_DECLARED and isinstance(v, bool):
                out[prefix + k] = v
            elif isinstance(v, dict) and not str(k).startswith("_"):
                out.update(declared_flags(v, f"{prefix}{k}."))
    return out


# ---------------------------------------------------------------------------
# fidelity
# ---------------------------------------------------------------------------
def _num(v) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)) and 0.0 <= float(v) <= 1.0:
        return float(v)
    return None


# Names that denote a whole-screen / whole-UI measure, not one component.
AGGREGATE_NAME = re.compile(
    r"^(full|full[_ ]?screen|screen|whole|overall|total|global|mean|average|all|ui|ui[_ ]?region|region|regions|"
    r"popup[_ ]?region)([_ ]?(ssim|score))?$|full[_ ]?screen|ui[_ ]?region", re.I)


def component_scores(fid: Any) -> dict[str, float] | None:
    """Per-component similarity numbers from a fidelity block, or None.

    Only `components` is read: {"components": {name: 0.97 | {"ssim": 0.97}}}
    or a list of {"name"/"component", "ssim"/"score"}. Whole-screen numbers
    (full_screen_ssim, ui_region_ssim, any *_ssim beside `components`) and
    `regions` (rectangles around the whole popup) are never read; entries
    whose name denotes an aggregate (screen, ui_region, overall, ...) are
    dropped. A malformed entry makes the whole block unusable (None). None
    also when no per-component number is left.
    """
    if not isinstance(fid, dict):
        return None
    comps = fid.get("components")
    out: dict[str, float] = {}
    if isinstance(comps, dict):
        items = list(comps.items())
    elif isinstance(comps, list):
        items = [((c or {}).get("name") or (c or {}).get("component"), c) for c in comps if isinstance(c, dict)]
    else:
        return None
    for name, v in items:
        if name is not None and AGGREGATE_NAME.search(str(name).strip()):
            continue
        score = _num(v) if not isinstance(v, dict) else _num(v.get("ssim", v.get("score")))
        if name is None or score is None:
            return None  # malformed entry: the block is not usable evidence
        out[str(name)] = score
    return out or None


def grade(scores: dict[str, float], floor: float, review_below: float) -> dict:
    below = {k: round(v, 4) for k, v in scores.items() if v < floor}
    review = {k: round(v, 4) for k, v in scores.items() if floor <= v < review_below}
    return {"below_floor": below, "needs_review": review,
            "passed": {k: round(v, 4) for k, v in scores.items() if v >= review_below}}


def cut_edge_reason(e: dict) -> str:
    """One line for a cut edge found by _cut_edges (details / report tables)."""
    if e["orientation"] == "horizontal":
        where = f"y={e['at'] + 1}, x {e['span'][0]}-{e['span'][1]}"
    else:
        where = f"x={e['at'] + 1}, y {e['span'][0]}-{e['span'][1]}"
    layer = f", side of opaque raster {e['layer']}" if e.get("layer") else ""
    return (f"CUT_EDGE: straight {e['orientation']} cut edge at {where} ({e['length']} px{layer}) not in the "
            f"approved image: opaque rectangular crop / object not rebuilt (cắt vuông, ảnh chữ nhật đục)")


def native_keys(doc, boxes: dict) -> set[str]:
    """Components drawn natively from a recipe: a group with a `surface` group holding no raster (no Smart
    Object, no pixel layer). Read from the file, never from what the builder said."""
    from ._psd_doc import RASTER_KINDS

    by_path = {x.path: x for x in doc.layers}
    out = set()
    for key in boxes:
        x = by_path.get(key) or by_path.get(re.sub(r"#\d+$", "", key))
        if x is None or not x.is_group:
            continue
        surf = x.parents + [x.name, SURFACE]
        inner = [y for y in doc.layers if y.parents[:len(surf)] == surf]
        if any(y.parents == x.parents + [x.name] and y.name == SURFACE and y.is_group for y in doc.layers)                 and inner and not any(y.kind in RASTER_KINDS for y in inner if not y.is_group):
            out.add(key)
    return out


def native_structure(target: np.ndarray, comp: np.ndarray, boxes: dict, keys: set[str], cells: int = 8) -> dict:
    """{key: {"de_p90"}}: the main colours of each native component, target vs the PSD, on coarse cells (the
    recipe measure, user 08/12 point 4): a recipe built cleaner than the AI image is judged by structure."""
    from skimage.color import rgb2lab

    out = {}
    for key in keys:
        x0, y0, x1, y1 = (int(v) for v in boxes[key])
        a, b = target[y0:y1, x0:x1, :3].astype(float), comp[y0:y1, x0:x1, :3].astype(float)
        h, w = a.shape[:2]
        if h < 2 or w < 2:
            continue
        cell = max(8, int(round(min(w, h) / max(1, cells))))
        des = []
        for y in range(0, h, cell):
            for x in range(0, w, cell):
                ca = a[y:y + cell, x:x + cell].reshape(-1, 3).mean(0) / 255.0
                cb = b[y:y + cell, x:x + cell].reshape(-1, 3).mean(0) / 255.0
                des.append(float(np.sqrt(((rgb2lab(ca[None, None]) - rgb2lab(cb[None, None])) ** 2).sum())))
        out[key] = {"de_p90": round(float(np.percentile(des, 90)), 2)}
    return out


def component_verdicts(measures: dict, th: dict, blockers: dict[str, list[str]] | None = None,
                       texts: dict | None = None, native: dict | None = None) -> dict[str, dict]:
    """One final verdict per component, all checks together (kết luận cuối):
    block   any blocker (a cut edge, a structural error of a layer in or over the
            component: SO_OPAQUE_RECT_CROP, RASTER_OVER_SHAPE, hidden text...), or
            the M1 / M2 metric blocks (_fidelity.judge: SSIM < floor, ΔE00 >
            delta_e_block, OCR reads another text). A blocker wins over any score:
            a square cut is never "review" (user, 04/12).
    review  no blocker, SSIM < review_below or ΔE00 > delta_e_review.
    pass    otherwise.
    measures: {name: {ssim, delta_e, ...}} from measure_components; th from
    _fidelity.thresholds (mode standard / redraw); texts from
    _fidelity.text_components with an `ocr` record. Components named only by a
    blocker (not measured: skipped as < 0.1% of the canvas) are listed too."""
    from . import _fidelity as F

    blockers = blockers or {}
    texts = texts or {}
    out: dict[str, dict] = {}
    for name in list(measures) + [n for n in blockers if n not in measures]:
        m = measures.get(name)
        verdict, why, metric_block = F.judge(m, th, texts.get(name))
        reasons = list(dict.fromkeys(blockers.get(name) or []))
        rec: dict = {"similarity": None if m is None else round(m["ssim"], 4),
                     "delta_e": None if m is None else round(m["delta_e"], 2), "mode": th.get("mode", "standard")}
        if name in texts:
            rec["text"] = {k: v for k, v in texts[name].items() if k != "texts"}
        nat = (native or {}).get(name)
        if nat is not None and verdict == "block" and metric_block and not reasons                 and nat["de_p90"] <= float(th.get("native_de_p90_block", 40.0)):
            # user 08/12 (point 4): drawn natively from a recipe, cleaner than the AI image on purpose; its
            # structure matches, so a low similarity is the user's to judge, not a block
            rec.update(verdict="review", native=nat,
                       reasons=why + [f"dựng native từ công thức: cấu trúc khớp (màu chính ΔE p90 {nat['de_p90']}); "
                                      "độ giống thấp vì đã bỏ nhiễu của ảnh AI"])
        elif reasons or verdict == "block":
            rec.update(verdict="block", reasons=reasons + (why if verdict == "block" else []),
                       metric_block=metric_block)
        elif verdict == "review":
            rec.update(verdict="review", reasons=why)
        else:
            rec.update(verdict="pass", reasons=[])
        out[name] = rec
    return out


def metric_lists(verdicts: dict[str, dict]) -> dict:
    """below_floor (the metric itself blocks) / needs_review / passed, numbers
    {ssim, delta_e}; needs_review never names a blocked component."""
    def num(v):
        return {"ssim": v["similarity"], "delta_e": v["delta_e"]}
    return {"below_floor": {n: num(v) for n, v in verdicts.items() if v.get("metric_block")},
            "needs_review": {n: num(v) for n, v in verdicts.items() if v["verdict"] == "review"},
            "passed": {n: num(v) for n, v in verdicts.items()
                       if v["verdict"] == "pass" and v["similarity"] is not None}}


def verdict_lists(verdicts: dict[str, dict]) -> dict:
    """blocked / needs_review / passed name lists of component_verdicts (needs_review
    never names a blocked component)."""
    return {"blocked": sorted(n for n, v in verdicts.items() if v["verdict"] == "block"),
            "needs_review": sorted(n for n, v in verdicts.items() if v["verdict"] == "review"),
            "passed": sorted(n for n, v in verdicts.items() if v["verdict"] == "pass")}


def ssim_rgb(a: np.ndarray, b: np.ndarray) -> float:
    from skimage.metrics import structural_similarity

    h, w = a.shape[:2]
    win = min(7, h, w)
    if win % 2 == 0:
        win -= 1
    if win < 3:
        return float(np.mean(a == b))
    return float(structural_similarity(a, b, channel_axis=2, data_range=255, win_size=win))


def load_rgb(path) -> np.ndarray:
    from PIL import Image

    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def component_boxes(doc, container_canvas_ratio: float = 0.9) -> dict[str, list[int]]:
    """Components of a built PSD: its top-level visible groups AND top-level
    visible layers outside any group (N6 of review 2: `background`,
    `header_face`...), clipped to the canvas.
    A group covering >= container_canvas_ratio of the canvas is a container
    (or the scene): its visible children (groups and layers) are used
    instead. A single layer covering >= that ratio (the scene background) is
    not a component; it is still part of the whole-screen measure
    (screen_ssim). Duplicate names get a `#<z>` suffix so no two layers
    share one box."""
    from ._psd_doc import area, inter

    ca = doc.width * doc.height
    out: dict[str, list[int]] = {}

    def visit(parents: list[str], depth: int):
        for x in doc.layers:
            if x.parents != parents or not x.visible or x.opacity == 0:
                continue
            b = inter(x.bbox, doc.canvas)
            if area(b) <= 0:
                continue
            if area(b) >= container_canvas_ratio * ca:
                if x.is_group and depth < 3:
                    visit(parents + [x.name], depth + 1)
                continue  # whole-screen layer: counted only in the screen measure
            if parents and x.name == SURFACE:
                continue                                  # a component's own drawing, measured with it
            if x.is_group and x.name.endswith(WRAPPER_SUFFIX):
                visit(parents + [x.name], depth + 1)      # a scroll viewport only holds components
                continue
            key = x.name if not parents else x.path
            out[key if key not in out else f"{key}#{x.z}"] = list(b)
            # a component's own components (user 08/12: text and icons inside the button, cards inside the
            # panel) are measured too; its drawing (`surface`) is not a component of its own
            if x.is_group and depth < 8 and built_component(doc, x):
                visit(parents + [x.name], depth + 1)

    visit([], 0)
    return out


WRAPPER_SUFFIX = " | vùng cuộn"      # psd/ops.py: a scroll viewport group
SURFACE = "surface"
NOT_NATIVE = " | chưa native"


def built_component(doc, x) -> bool:
    """A group the skill built for one component (psd/ops.py): it holds its `surface` drawing, a scroll
    wrapper, its own Smart Object (named as the component) or a "| chưa native" one. Only such a group's
    nested layers are components of their own; the groups of a hand-built PSD are left as they were."""
    base = re.sub(r"#\d+$", "", x.name)
    for c in doc.layers:
        if c.parents != x.parents + [x.name]:
            continue
        if (c.is_group and c.name == SURFACE) or c.name.endswith(WRAPPER_SUFFIX) or c.name.endswith(NOT_NATIVE)                 or (not c.is_group and c.name == base):
            return True
    return False


def measure_components(a: np.ndarray, b: np.ndarray, boxes: dict) -> tuple[dict, list]:
    """Fidelity of each component, metric M1 (decided by the user 04/12/2026,
    see _fidelity): a = approved demo, b = PSD composite / render / assembled
    screen. Returns ({name: {ssim, delta_e, delta_e_p90, align, box}}, skipped)."""
    from . import _fidelity as F

    return F.measure_components(a, b, boxes)


def identity_components(a: np.ndarray, b: np.ndarray, boxes: dict) -> dict[str, float]:
    """SSIM RGB per component crop: an IDENTITY check (is this render the
    composite of that PSD, >= 0.98), not a fidelity measure."""
    scores = {}
    for name, (x0, y0, x1, y1) in boxes.items():
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(a.shape[1], int(x1)), min(a.shape[0], int(y1))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        scores[name] = ssim_rgb(a[y0:y1, x0:x1], b[y0:y1, x0:x1])
    return scores


def screen_ssim(a: np.ndarray, b: np.ndarray, max_side: int = 4096) -> float:
    """Whole-image SSIM RGB (same pair, same size); box-downscaled only above
    max_side px, i.e. never for a normal game canvas."""
    h, w = a.shape[:2]
    k = max(1, int(np.ceil(max(h, w) / max_side)))
    if k > 1:
        hh, ww = (h // k) * k, (w // k) * k

        def down(x):
            return x[:hh, :ww].reshape(hh // k, k, ww // k, k, -1).mean(axis=(1, 3))

        a, b = down(a.astype(float)), down(b.astype(float))
    from skimage.metrics import structural_similarity

    return float(structural_similarity(a, b, channel_axis=2, data_range=255, win_size=7))


def fidelity_entries(report: Any) -> dict[str, Any]:
    """Map screen/layout -> fidelity block for a fidelity, psd or delivery report."""
    if not isinstance(report, dict):
        return {}
    if isinstance(report.get("fidelity"), dict) and ("files" in report or "formats" in report):
        return {k: v for k, v in public_items(report["fidelity"])}
    out = {}
    for k, v in public_items(report):
        if isinstance(v, dict):
            out[k] = v.get("fidelity", v) if ("psd" in v or "fidelity" in v) else v
    return out


def is_psd_report(obj: Any) -> bool:
    if not isinstance(obj, dict) or "files" in obj or "formats" in obj:
        return False
    vals = [v for _, v in public_items(obj)]
    return bool(vals) and all(isinstance(v, dict) and ("psd" in v or "psd_sha256" in v) for v in vals)


def is_delivery_report(obj: Any) -> bool:
    return isinstance(obj, dict) and "files" in obj and ("formats" in obj or "layouts" in obj)


def match_layout(key: str, layout: str) -> bool:
    """`album` (screen) matches `album__production_v1` (layout stem, SX-097)."""
    return key == layout or layout.startswith(key + "__")


def find_for_layout(mapping: dict, layout: str):
    if layout in mapping:
        return mapping[layout]
    for k, v in mapping.items():
        if match_layout(k, layout):
            return v
    return None


# ---------------------------------------------------------------------------
# editability (K2 / SX-133): a real edit trial, measured
# ---------------------------------------------------------------------------
def edit_trials(entry: Any, min_delta_e: float) -> dict:
    ed = entry.get("editability") if isinstance(entry, dict) else None
    trials = ed.get("trials") if isinstance(ed, dict) else None
    good, bad = [], []
    for t in trials or []:
        if not isinstance(t, dict) or not t.get("component") or not t.get("property"):
            bad.append({"trial": t, "why": "missing component/property"})
            continue
        de = t.get("region_delta_e_mean", t.get("delta_e"))
        if isinstance(de, (int, float)) and not isinstance(de, bool):
            (good if de >= min_delta_e else bad).append(
                {"component": t["component"], "property": t["property"], "region_delta_e_mean": de,
                 **({} if de >= min_delta_e else {"why": f"visible change {de} < {min_delta_e}"})})
            continue
        exp, got = t.get("expected_text"), t.get("ocr_after")
        if isinstance(exp, str) and exp and isinstance(got, str):
            (good if got.strip() == exp.strip() else bad).append(
                {"component": t["component"], "property": t["property"], "expected_text": exp, "ocr_after": got,
                 **({} if got.strip() == exp.strip() else {"why": "OCR after edit does not read the new text"})})
            continue
        bad.append({"component": t["component"], "property": t["property"], "why": "no measured change"})
    return {"measured": good, "rejected": bad, "has_block": isinstance(ed, dict)}


# ---------------------------------------------------------------------------
# kit layout
# ---------------------------------------------------------------------------
class Kit:
    """A kit directory: briefs/export.json and export/*_report.json.

    `mounts` maps a kit-relative path to a file stored elsewhere (a large PSD
    kept in the corpus instead of being copied into a fixture kit). A mounted
    file under export/delivery/ counts as delivered.
    """

    def __init__(self, root: Path, mounts: dict | None = None):
        self.root = Path(root)
        self.mounts = {self.norm(k): Path(v) for k, v in (mounts or {}).items()}

    @staticmethod
    def norm(rel) -> str:
        r = str(rel).replace("\\", "/")
        while r.startswith("./"):
            r = r[2:]
        return r

    def _opt(self, rel: str):
        p = self.root / rel
        return read_json(p) if p.is_file() else None

    @property
    def brief(self):
        return self._opt("briefs/export.json")

    @property
    def delivery_report(self):
        return self._opt("export/delivery_report.json")

    @property
    def psd_report(self):
        return self._opt("export/psd_report.json")

    @property
    def fidelity_report(self):
        return self._opt("export/fidelity_report.json")

    @property
    def sprite_report(self):
        return self._opt("export/sprite_quality_report.json")

    def path(self, rel: str) -> Path:
        m = self.mounts.get(self.norm(rel))
        if m is not None:
            return m
        p = Path(rel)
        return p if p.is_absolute() else self.root / rel

    def on_disk(self) -> list[str]:
        """B5: the files really under export/delivery (plus mounted ones) ARE
        the delivery; a report's file list is only checked against them."""
        d = self.root / "export" / "delivery"
        files = sorted(str(p.relative_to(self.root)).replace("\\", "/") for p in d.rglob("*") if p.is_file()) \
            if d.is_dir() else []
        files += [k for k in sorted(self.mounts)
                  if k.startswith("export/delivery/") and k not in files and self.mounts[k].is_file()]
        return files

    def delivered(self, delivery: dict | None = None) -> list[str]:
        return self.on_disk()


def layout_of_file(rel: str) -> str:
    return Path(rel).stem


def formats_of(*objs) -> list[str]:
    for o in objs:
        if isinstance(o, dict) and isinstance(o.get("formats"), list):
            return [str(f) for f in o["formats"]]
    return []


def declared_formats(*objs) -> list[list[str]]:
    """The `formats` list of every object that declares one."""
    return [[str(f) for f in o["formats"]] for o in objs
            if isinstance(o, dict) and isinstance(o.get("formats"), list)]
