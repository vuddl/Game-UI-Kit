"""Shared assessment for the delivery.* gates.

Builds one picture of a delivery from whatever input the gate got:
  - a kit directory (briefs/export.json, export/*_report.json, export/delivery/...)
  - a single report JSON (psd_report, delivery_report, or a {brief, delivery_report}
    bundle), with more reports passed through spec["context"].
Then measures, per delivered layout, the evidence that exists: component
fidelity numbers, measured edit trials, hash binding of the delivered file,
and (kit mode) static psd-tools checks of the delivered PSD.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np

from . import _psd_checks as C
from . import _psd_doc as D
from . import _psd_evidence as E

PSD_FORMATS = ("screen_psd", "components_psd")
SPRITE_FORMATS = ("ui_kit",)


class Ctx:
    def __init__(self, spec: dict, params: dict):
        self.kit: E.Kit | None = None
        self.brief = self.delivery = self.psd_report = self.fidelity_report = self.sprite_report = None
        path = spec["path"]
        path = path[0] if isinstance(path, list) else path
        if Path(path).is_dir():
            self.kit = E.Kit(path)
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
        for name, p in (spec.get("context") or {}).items():
            obj = E.read_json(p)
            if name in ("psd_report", "delivery_report", "brief", "fidelity_report", "sprite_report"):
                setattr(self, "delivery" if name == "delivery_report" else name, obj)
        self.formats = [str(f) for f in (params.get("formats") or E.formats_of(self.delivery, self.brief))]
        if not self.formats and self.psd_report:
            self.formats = ["screen_psd"]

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
def _lab_delta(before: np.ndarray, after: np.ndarray) -> float:
    from skimage.color import deltaE_ciede2000, rgb2lab

    return float(deltaE_ciede2000(rgb2lab(before / 255.0), rgb2lab(after / 255.0)).mean())


def _remeasure_trial(ctx: Ctx, t: dict) -> dict | None:
    """Kit mode: if a trial names before/after renders and a bbox, measure it."""
    if not ctx.kit or not all(k in t for k in ("before", "after", "bbox")):
        return None
    from PIL import Image

    pb, pa = ctx.kit.path(t["before"]), ctx.kit.path(t["after"])
    if not pb.is_file() or not pa.is_file():
        return {"why": "trial render missing", "before": str(pb), "after": str(pa)}
    x0, y0, x1, y1 = [int(v) for v in t["bbox"]]
    b = np.asarray(Image.open(pb).convert("RGB"))[y0:y1, x0:x1].astype(float)
    a = np.asarray(Image.open(pa).convert("RGB"))[y0:y1, x0:x1].astype(float)
    if b.size == 0 or b.shape != a.shape:
        return {"why": "trial renders do not cover bbox"}
    return {"measured_delta_e": round(_lab_delta(b, a), 2)}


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
    run_static = bool(params.get("static_checks", True))
    psd_map = dict(E.public_items(ctx.psd_report or {}))
    deliv_fid = E.fidelity_entries(ctx.delivery) if ctx.delivery else {}
    fid_map = E.fidelity_entries(ctx.fidelity_report) if ctx.fidelity_report else {}
    out = {}
    for layout in ctx.psd_layouts():
        entry = E.find_for_layout(psd_map, layout)
        rec: dict[str, Any] = {"report_entry": entry is not None}
        fid = None
        for source in ((entry or {}).get("fidelity") if isinstance(entry, dict) else None,
                       E.find_for_layout(deliv_fid, layout), E.find_for_layout(fid_map, layout)):
            if E.component_scores(source) is not None:
                fid = source
                break
        scores = E.component_scores(fid)
        rec["component_metrics"] = scores is not None
        if scores is not None:
            rec.update(E.grade(scores, floor, review_below))
        # editability: measured trials in the psd report entry (or delivery entry)
        ed_src = entry if isinstance(entry, dict) and "editability" in entry else \
            E.find_for_layout((ctx.delivery or {}).get("editability") or {}, layout)
        if ed_src is not None and "editability" not in (ed_src or {}):
            ed_src = {"editability": ed_src}
        tr = E.edit_trials(ed_src or {}, min_de)
        rec["edit_trials"] = tr["measured"]
        if tr["rejected"]:
            rec["edit_trials_rejected"] = tr["rejected"]
        if ctx.kit and isinstance((ed_src or {}).get("editability"), dict):
            for t in (ed_src["editability"].get("trials") or []):
                m = _remeasure_trial(ctx, t) if isinstance(t, dict) else None
                if m:
                    rec.setdefault("edit_remeasured", []).append({"component": t.get("component"), **m})
        # hash binding + static structure (kit only)
        p = ctx.delivered_psd(layout)
        if ctx.kit:
            if p is None or not p.is_file():
                rec["delivered_file"] = None
            else:
                rec["delivered_file"] = str(p)
                actual = D.file_sha(p)
                claimed = (entry or {}).get("psd_sha256") if isinstance(entry, dict) else None
                rec["hash_match"] = (claimed == actual) if claimed else None
                if run_static:
                    rec["static_failures"] = static_checks(p)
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
