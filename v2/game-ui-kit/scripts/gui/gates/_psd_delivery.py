"""Shared assessment for the delivery.* gates.

Builds one picture of a delivery from whatever input the gate got:
  - a kit directory (briefs/export.json, export/*_report.json, export/delivery/...)
  - a single report JSON (psd_report, delivery_report, or a {brief, delivery_report}
    bundle), with more reports passed through spec["context"].
Then, per delivered layout, it re-measures the evidence instead of reading it:

  binding     psd_report.<layout>.psd_sha256 must equal the delivered file.
  fidelity    psd_report.<layout>.fidelity.render / .target ({path, sha256}): the
              Photoshop render of the saved PSD and the approved demo. The render
              must match the PSD canvas (and the PSD's own saved composite when the
              file carries one). SSIM is recomputed on the bboxes of the PSD's
              top-level groups (E.component_boxes) and graded with N6; reported
              per-component numbers must name those groups and agree with the
              measurement.
  editability psd_report.<layout>.editability.trials[]: each with component (a
              layer/group of the PSD), bbox, before/after ({path, sha256}). ΔE00 in
              the bbox is always re-measured; a text trial (expected_text) is also
              read back with OCR. Reported numbers must agree with the measurement.

A report JSON without a kit has no files to measure: it is never accepted
(evidence_unverifiable); declared negatives in it are still believed.
Context entries whose name is a kit-relative path (contains "/") mount an
external file into the kit (e.g. a corpus PSD as export/delivery/PSD/x.psd).
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np

from . import _psd_doc as D
from . import _psd_evidence as E

PSD_FORMATS = ("screen_psd", "components_psd")
SPRITE_FORMATS = ("ui_kit",)
KNOWN_FORMATS = PSD_FORMATS + SPRITE_FORMATS
REPORT_NAMES = ("psd_report", "delivery_report", "brief", "fidelity_report", "sprite_report")

EVIDENCE_DEFAULTS = {
    "fidelity_report_tolerance": 0.01,   # |reported - measured| SSIM allowed
    "render_min_ssim": 0.98,             # render vs the PSD's saved composite
    "delta_e_tolerance_abs": 1.0,        # |reported - measured| ΔE allowed: max(abs, rel * measured)
    "delta_e_tolerance_rel": 0.10,
    "before_max_delta_e": 2.0,           # trial "before" must be the delivered render in the bbox
    "trial_min_component_overlap": 0.5,  # share of the trial bbox inside the component bbox
    "container_canvas_ratio": 0.9,
    "min_trials": 1,
    "ocr_min_confidence": 0.6,
}


class Ctx:
    def __init__(self, spec: dict, params: dict):
        self.kit: E.Kit | None = None
        self.brief = self.delivery = self.psd_report = self.fidelity_report = self.sprite_report = None
        path = spec.get("path") if isinstance(spec, dict) else None
        path = (path[0] if path else None) if isinstance(path, list) else path
        if path is None:
            raise KeyError("input.path")
        ctx = (spec.get("context") or {}) if isinstance(spec, dict) else {}
        mounts = {k: v for k, v in ctx.items() if "/" in str(k) or "\\" in str(k)}
        if Path(path).is_dir():
            self.kit = E.Kit(path, mounts)
            self.brief = self.kit.brief
            self.delivery = self.kit.delivery_report
            self.psd_report = self.kit.psd_report
            self.fidelity_report = self.kit.fidelity_report
            self.sprite_report = self.kit.sprite_report
        else:
            obj = E.read_json(path)
            if E.is_psd_report(obj):
                self.psd_report = obj
            elif E.is_delivery_report(obj):
                self.delivery = obj
            elif isinstance(obj, dict):
                self.brief = obj.get("brief") if isinstance(obj.get("brief"), dict) else (
                    obj if obj.get("form") == "export" else None)
                dr = obj.get("delivery_report")
                self.delivery = dr if isinstance(dr, dict) else None
        for name, p in ctx.items():
            if name in REPORT_NAMES:
                setattr(self, "delivery" if name == "delivery_report" else name, E.read_json(p))
        self.formats = [str(f) for f in (params.get("formats") or E.formats_of(self.delivery, self.brief))]
        if not self.formats and self.psd_report:
            self.formats = ["screen_psd"]

    @property
    def json_only(self) -> bool:
        return self.kit is None

    def unsupported_formats(self) -> list[str]:
        return [f for f in self.formats if f not in KNOWN_FORMATS]

    # ---- what was delivered ----------------------------------------------
    def files(self) -> list[str]:
        if self.kit:
            return self.kit.delivered(self.delivery)
        return list((self.delivery or {}).get("files") or [])

    def psd_layouts(self) -> list[str]:
        files = [f for f in self.files() if f.lower().endswith((".psd", ".psb"))]
        if files:
            return [E.layout_of_file(f) for f in files]
        for src in (self.delivery, self.brief):
            if isinstance(src, dict) and isinstance(src.get("layouts"), list) and src["layouts"]:
                return [str(x) for x in src["layouts"]]
        return [k for k, _ in E.public_items(self.psd_report or {})]

    def delivered_psd(self, layout: str) -> Path | None:
        if not self.kit:
            return None
        for f in self.files():
            if f.lower().endswith((".psd", ".psb")) and E.layout_of_file(f) == layout:
                return self.kit.path(f)
        return None

    def background_choice(self) -> str | None:
        b = self.brief or {}
        choice = b.get("background")
        if not choice:
            v = ((b.get("answers") or {}).get("background") or {}).get("value")
            choice = v.get("choice") if isinstance(v, dict) else v
        return str(choice) if choice else None

    def quality_status(self) -> str | None:
        for src in (self.delivery, self.brief):
            if isinstance(src, dict) and "quality_status" in src:
                return str(src["quality_status"])
        return None

    def ignored_flags(self) -> dict:
        out = {}
        for name in ("brief", "delivery", "psd_report"):
            out.update(E.declared_flags(getattr(self, name), f"{name}."))
        return out


# ---------------------------------------------------------------------------
# file references in a report
# ---------------------------------------------------------------------------
def _ref(block: dict, key: str) -> tuple[Any, Any]:
    """`key` as {"path", "sha256"} or a path string with a sibling `<key>_sha256`."""
    v = block.get(key) if isinstance(block, dict) else None
    if isinstance(v, dict):
        return v.get("path"), v.get("sha256")
    if isinstance(v, str):
        return v, block.get(f"{key}_sha256")
    return None, (block.get(f"{key}_sha256") if isinstance(block, dict) else None)


def _resolve(ctx: Ctx, block: dict, key: str) -> dict:
    """{"path", "file", "sha_ok": True|False|None, "status": ok|missing|unbound|stale}."""
    rel, sha = _ref(block, key)
    out: dict[str, Any] = {"ref": rel, "claimed_sha256": sha}
    if not rel or not ctx.kit:
        out["status"] = "missing"
        return out
    f = ctx.kit.path(str(rel))
    out["file"] = f
    if not f.is_file():
        out["status"] = "missing"
        return out
    actual = D.file_sha(f)
    out["sha256"] = actual
    out["status"] = "unbound" if not sha else ("ok" if sha == actual else "stale")
    return out


def _lab_delta(before: np.ndarray, after: np.ndarray) -> float:
    from skimage.color import deltaE_ciede2000, rgb2lab

    return float(deltaE_ciede2000(rgb2lab(before / 255.0), rgb2lab(after / 255.0)).mean())


_IMG_CACHE: dict[str, np.ndarray] = {}
_MEASURE_CACHE: dict[tuple, Any] = {}


def _img(f: Path, sha: str) -> np.ndarray:
    if sha not in _IMG_CACHE:
        if len(_IMG_CACHE) > 8:
            _IMG_CACHE.pop(next(iter(_IMG_CACHE)))
        _IMG_CACHE[sha] = E.load_rgb(f)
    return _IMG_CACHE[sha]


def _norm_text(t: str) -> str:
    t = unicodedata.normalize("NFKC", str(t)).casefold()
    return re.sub(r"\s+", "", t)


def _ocr(arr: np.ndarray, min_conf: float) -> list[str] | None:
    """OCR texts of an RGB crop, or None when the engine fails (twice)."""
    from ._sprite_util import ocr_text

    rgba = np.ascontiguousarray(np.dstack([arr.astype(np.uint8), np.full(arr.shape[:2], 255, np.uint8)]))
    for _ in range(2):
        try:
            return [h["text"] for h in ocr_text(rgba, min_conf=min_conf)]
        except Exception:
            continue
    return None


# ---------------------------------------------------------------------------
# fidelity, re-measured
# ---------------------------------------------------------------------------
def _measure_fidelity(ctx: Ctx, doc: D.Doc, fid: Any, p: dict, floor: float, review_below: float) -> dict:
    res: dict[str, Any] = {"measured": False, "missing": [], "unbound": [], "stale": []}
    block = fid if isinstance(fid, dict) else {}
    refs = {k: _resolve(ctx, block, k) for k in ("render", "target")}
    for k, r in refs.items():
        if r["status"] != "ok":
            res[r["status"]].append(k)
        res[f"{k}_ref"] = r.get("ref")
    if res["missing"]:
        return res
    render = _img(refs["render"]["file"], refs["render"]["sha256"])
    target = _img(refs["target"]["file"], refs["target"]["sha256"])
    res["target_identical_to_render"] = refs["render"]["sha256"] == refs["target"]["sha256"]
    if render.shape[:2] != (doc.height, doc.width) or target.shape != render.shape:
        res["render_not_of_psd"] = {"why": "image size differs from the PSD canvas",
                                    "canvas": [doc.width, doc.height], "render": list(render.shape[1::-1]),
                                    "target": list(target.shape[1::-1])}
        return res
    key = ("fid", doc.sha256, refs["render"]["sha256"], refs["target"]["sha256"], p["container_canvas_ratio"])
    if key not in _MEASURE_CACHE:
        preview_ssim = None
        try:
            if doc.psd.has_preview():
                prev = np.asarray(doc.psd.topil().convert("RGB"))
                if prev.shape == render.shape:
                    preview_ssim = round(E.ssim_rgb(render, prev), 4)
        except Exception:
            preview_ssim = None
        boxes = E.component_boxes(doc, p["container_canvas_ratio"])
        _MEASURE_CACHE[key] = (preview_ssim, boxes, E.measure_components(target, render, boxes))
    preview_ssim, boxes, measured = _MEASURE_CACHE[key]
    res["render_vs_psd_composite_ssim"] = preview_ssim
    if preview_ssim is not None and preview_ssim < p["render_min_ssim"]:
        res["render_not_of_psd"] = {"why": "render differs from the composite saved in the PSD",
                                    "ssim": preview_ssim, "min": p["render_min_ssim"]}
    if not measured:
        res["no_components"] = True
        return res
    res["measured"] = True
    res["components"] = {k: round(v, 4) for k, v in measured.items()}
    res.update(E.grade(measured, floor, review_below))
    reported = E.component_scores(block)
    res["reported"] = reported is not None
    if reported:
        unknown = sorted(set(reported) - set(measured))
        if unknown:
            res["unknown_components"] = unknown
        tol = p["fidelity_report_tolerance"]
        mism = {k: {"reported": v, "measured": round(measured[k], 4)} for k, v in reported.items()
                if k in measured and abs(v - measured[k]) > tol}
        if mism:
            res["report_mismatch"] = mism
    return res


# ---------------------------------------------------------------------------
# editability trials, re-measured
# ---------------------------------------------------------------------------
def _component_bbox(doc: D.Doc, name: str):
    hits = [x for x in doc.layers if x.name == name or x.path == name]
    if not hits:
        return None
    bs = [x.bbox for x in hits if D.area(x.bbox) > 0]
    if not bs:
        return None
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def _measure_trial(ctx: Ctx, doc: D.Doc, t: Any, render: dict | None, p: dict, min_de: float) -> dict:
    """status: valid | unverified (cannot be measured) | invalid (measured, not a real edit)."""
    if not isinstance(t, dict):
        return {"status": "unverified", "why": "trial is not an object"}
    rec: dict[str, Any] = {"component": t.get("component"), "property": t.get("property")}
    why: list[str] = []
    mismatch: list[str] = []
    comp_box = _component_bbox(doc, str(t.get("component"))) if t.get("component") else None
    if comp_box is None:
        why.append("component is not a layer/group of the delivered PSD")
        rec["component_unknown"] = bool(t.get("component"))
    bbox = t.get("bbox")
    ok_box = isinstance(bbox, list) and len(bbox) == 4 and all(isinstance(v, (int, float)) for v in bbox)
    if ok_box:
        x0, y0, x1, y1 = [int(v) for v in bbox]
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(doc.width, x1), min(doc.height, y1)
        ok_box = x1 - x0 >= 3 and y1 - y0 >= 3
    if not ok_box:
        why.append("bbox missing or outside the canvas")
    refs = {k: _resolve(ctx, t, k) for k in ("before", "after")}
    for k, r in refs.items():
        if r["status"] == "missing":
            why.append(f"{k} image missing ({r.get('ref')})")
        elif r["status"] in ("unbound", "stale"):
            rec.setdefault(r["status"], []).append(k)
    if why:
        rec.update(status="unverified", why=why)
        return rec
    b = _img(refs["before"]["file"], refs["before"]["sha256"])
    a = _img(refs["after"]["file"], refs["after"]["sha256"])
    if b.shape[:2] != (doc.height, doc.width) or a.shape != b.shape:
        rec.update(status="unverified", why=["before/after size differs from the PSD canvas"])
        return rec
    exp = t.get("expected_text")
    key = ("trial", refs["before"]["sha256"], refs["after"]["sha256"], (x0, y0, x1, y1),
           render["sha256"] if render else None, exp if isinstance(exp, str) else None)
    if key not in _MEASURE_CACHE:
        crop_b = b[y0:y1, x0:x1].astype(float)
        crop_a = a[y0:y1, x0:x1].astype(float)
        de = round(_lab_delta(crop_b, crop_a), 2)
        before_de = None
        if render is not None:
            r_arr = _img(render["file"], render["sha256"])
            if r_arr.shape == b.shape:
                before_de = round(_lab_delta(r_arr[y0:y1, x0:x1].astype(float), crop_b), 2)
        texts = _ocr(a[y0:y1, x0:x1], p["ocr_min_confidence"]) if isinstance(exp, str) and exp else None
        if texts is not None or not (isinstance(exp, str) and exp):
            _MEASURE_CACHE[key] = (de, before_de, texts)
        else:
            rec.update(status="unverified", why=["OCR engine failed on the after image"], measured_delta_e=de)
            return rec
    de, before_de, texts = _MEASURE_CACHE[key]
    rec["bbox"] = [x0, y0, x1, y1]
    rec["measured_delta_e"] = de
    if before_de is not None:
        rec["before_vs_render_delta_e"] = before_de
        if before_de > p["before_max_delta_e"]:
            mismatch.append(f"before differs from the delivered render in the bbox (ΔE {before_de})")
    overlap = D.area(D.inter((x0, y0, x1, y1), comp_box)) / D.area((x0, y0, x1, y1))
    rec["component_overlap"] = round(overlap, 3)
    if overlap < p["trial_min_component_overlap"]:
        mismatch.append(f"bbox lies outside component {t.get('component')} ({overlap:.2f})")
    reported = t.get("region_delta_e_mean", t.get("delta_e"))
    if isinstance(reported, (int, float)) and not isinstance(reported, bool):
        tol = max(p["delta_e_tolerance_abs"], p["delta_e_tolerance_rel"] * de)
        rec["reported_delta_e"] = reported
        if abs(reported - de) > tol:
            mismatch.append(f"reported ΔE {reported} != measured {de} (tol {tol:.2f})")
    valid = de >= min_de
    if texts is not None:
        joined = " ".join(texts)
        read_ok = _norm_text(exp) in _norm_text(joined)
        rec.update(expected_text=exp, ocr_measured=joined, ocr_reads_expected=read_ok)
        got = t.get("ocr_after")
        if isinstance(got, str) and (_norm_text(got) == _norm_text(exp)) != read_ok:
            mismatch.append(f"reported ocr_after {got!r} but OCR reads {joined!r}")
        valid = read_ok and de > 0
    if mismatch:
        rec.update(status="invalid", mismatch=mismatch)
    elif not valid:
        rec.update(status="invalid", why=["measured change too small" if texts is None else
                                          "OCR does not read the new text"])
    else:
        rec["status"] = "valid"
    return rec


# ---------------------------------------------------------------------------
def static_checks(path: Path) -> dict:
    """psd-tools checks of a delivered PSD with the decided defaults."""
    from . import psd as G

    spec = {"kind": "psd", "path": path}
    out = {}
    for name, fn, params in (
        ("psd.hidden_editable_text", G.hidden_editable_text, {}),
        ("psd.material_over_shape", G.material_over_shape, {}),
        ("psd.effects_baked", G.effects_baked, {}),
    ):
        r = fn(spec, params)
        if not r.ok:
            out[name] = r.codes
    return out


def assess_psd(ctx: Ctx, params: dict) -> dict:
    floor = float(params.get("floor", E.FIDELITY_DEFAULTS["floor"]))
    review_below = float(params.get("review_below", E.FIDELITY_DEFAULTS["review_below"]))
    min_de = float(params.get("min_region_delta_e", E.EDIT_DEFAULTS["min_region_delta_e"]))
    p = {k: type(v)(params.get(k, v)) for k, v in EVIDENCE_DEFAULTS.items()}
    run_static = bool(params.get("static_checks", True))
    psd_map = dict(E.public_items(ctx.psd_report or {}))
    deliv_fid = E.fidelity_entries(ctx.delivery) if ctx.delivery else {}
    fid_map = E.fidelity_entries(ctx.fidelity_report) if ctx.fidelity_report else {}
    out = {}
    for layout in ctx.psd_layouts():
        entry = E.find_for_layout(psd_map, layout)
        entry = entry if isinstance(entry, dict) else None
        rec: dict[str, Any] = {"report_entry": entry is not None}
        fid_sources = [(entry or {}).get("fidelity"), E.find_for_layout(deliv_fid, layout),
                       E.find_for_layout(fid_map, layout)]
        reported = next((E.component_scores(f) for f in fid_sources if E.component_scores(f) is not None), None)
        rec["component_metrics_reported"] = reported is not None
        ed_src = entry if entry is not None and "editability" in entry else \
            E.find_for_layout((ctx.delivery or {}).get("editability") or {}, layout)
        if ed_src is not None and "editability" not in (ed_src or {}):
            ed_src = {"editability": ed_src}
        ed = (ed_src or {}).get("editability")
        trials = (ed.get("trials") if isinstance(ed, dict) else None) or []

        if ctx.json_only:
            # Nothing to measure: report what is claimed, verify nothing.
            rec["evidence_unverifiable"] = True
            rec["fidelity_measured"] = False
            rec["valid_trials"] = 0
            if reported is not None:
                g = E.grade(reported, floor, review_below)
                rec["reported_below_floor"] = g["below_floor"]   # a declared negative is believed
            rec["claimed_trials"] = E.edit_trials(ed_src or {}, min_de)["measured"]
            out[layout] = rec
            continue

        path = ctx.delivered_psd(layout)
        if path is None or not path.is_file():
            rec["delivered_file"] = None
            rec["fidelity_measured"] = False
            rec["valid_trials"] = 0
            out[layout] = rec
            continue
        rec["delivered_file"] = str(path)
        doc = D.load(path)
        claimed = (entry or {}).get("psd_sha256")
        rec["psd_sha256"] = {"claimed": claimed, "actual": doc.sha256}
        rec["hash"] = "unbound" if not claimed else ("ok" if claimed == doc.sha256 else "stale")

        # fidelity: prefer the psd_report entry's block (it names render/target)
        fid = next((f for f in fid_sources if isinstance(f, dict) and _ref(f, "render")[0]), fid_sources[0])
        fr = _measure_fidelity(ctx, doc, fid, p, floor, review_below)
        rec["fidelity"] = fr
        rec["fidelity_measured"] = fr["measured"] and "render_not_of_psd" not in fr and not fr["stale"]
        if fr["measured"]:
            rec["below_floor"] = fr["below_floor"]
            rec["needs_review"] = fr["needs_review"]

        render = None
        rr = _resolve(ctx, fid if isinstance(fid, dict) else {}, "render")
        if rr["status"] in ("ok", "unbound"):
            render = rr
        tr = [_measure_trial(ctx, doc, t, render, p, min_de) for t in trials]
        rec["trials"] = tr
        rec["valid_trials"] = sum(t["status"] == "valid" for t in tr)
        rec["unverified_trials"] = sum(t["status"] == "unverified" for t in tr)
        rec["trial_mismatch"] = sum(bool(t.get("mismatch")) for t in tr)
        rec["trial_component_unknown"] = sum(bool(t.get("component_unknown")) for t in tr)
        rec["editability_verified"] = rec["valid_trials"] >= p["min_trials"] and not rec["unverified_trials"]
        rec["unbound"] = sorted(set(fr["unbound"] + [k for t in tr for k in t.get("unbound", [])]
                                    + (["psd"] if rec["hash"] == "unbound" else [])))
        rec["stale"] = sorted(set(fr["stale"] + [k for t in tr for k in t.get("stale", [])]
                                  + (["psd"] if rec["hash"] == "stale" else [])))
        if run_static:
            rec["static_failures"] = static_checks(path)
        out[layout] = rec
    return out


def _pixel_hashes(path: Path) -> set[str]:
    from PIL import Image

    data = path.read_bytes()
    out = {hashlib.sha256(data).hexdigest()}
    try:
        im = Image.open(path).convert("RGBA")
        out.add(hashlib.sha256(im.tobytes()).hexdigest())
    except Exception:
        pass
    return out


def assess_sprites(ctx: Ctx) -> dict:
    """SX-049: every delivered sprite has a QA entry bound to its current pixels
    and a recorded visual review."""
    pngs = [f for f in ctx.files() if f.lower().endswith(".png") and "/demo/" not in f.replace("\\", "/")]
    rep = (ctx.sprite_report or {}).get("elements") if isinstance(ctx.sprite_report, dict) else None
    res = {"report": rep is not None, "sprites": len(pngs), "missing": [], "stale": [], "not_reviewed": []}
    if rep is None:
        return res
    by_hash = {}
    for name, e in rep.items():
        if isinstance(e, dict) and e.get("pixel_sha256"):
            by_hash[e["pixel_sha256"]] = (name, e)
    for f in pngs:
        p = ctx.kit.path(f) if ctx.kit else None
        if p is None or not p.is_file():
            continue
        hit = next((by_hash[h] for h in _pixel_hashes(p) if h in by_hash), None)
        stem = Path(f).stem
        if hit is None:
            named = [k for k in rep if Path(k).name == stem]
            (res["stale"] if named else res["missing"]).append(f)
        elif hit[1].get("visual_reviewed") is not True:
            res["not_reviewed"].append(f)
    return res
