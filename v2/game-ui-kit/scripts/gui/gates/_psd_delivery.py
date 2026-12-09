"""Shared assessment for the delivery.* gates (and data.export_quality_report).

Builds one picture of a delivery from whatever input the gate got:
  - a kit directory (briefs/export.json, export/*_report.json, export/delivery/...)
  - a single report JSON (psd_report, delivery_report, or a {brief, delivery_report}
    bundle), with more reports passed through spec["context"].
Then, per delivered layout, it re-measures the evidence instead of reading it.

What is delivered (B5): the files really under export/delivery (plus files
mounted there) are the source of truth. A delivery_report.files list is only
checked against them: a delivered file it does not list is UNLISTED, a listed
file that is not there is MISSING. Formats are the union of params.formats
and the formats the kit declares (brief, delivery report); when they differ
the gate reports a conflict instead of letting params override the kit.

Per delivered PSD layout (kit mode):

  binding     psd_report.<layout>.psd_sha256 must equal the delivered file.
  composite   the delivered PSD must carry its saved composite (Maximize
              Compatibility); without it nothing can be measured
              (composite_missing, fail-closed).
  target      psd_report.<layout>.fidelity.target {path, sha256} is the approved
              demo: its sha256 must equal an approved image of the screen's
              approval record in the kit (briefs/mockup/demos.json
              approved_demo/approved_sha256, briefs/mockup/<screen>.json
              approved_concept/approved_sha256, style/approvals/<screen>/*),
              read with data.approval_record's own reader; an inconsistent record
              (N11) does not count. A target that is the render itself (same
              sha256, or whole-image SSIM >= target_max_screen_ssim vs the PSD
              composite or the render) is rejected.
  fidelity    metric M1, decided by the user 04/12/2026 (_fidelity: SSIM of the luma
              after aligning the demo ±4% / scale 0.95-1.05, cap 512 px, blur σ1.5,
              half resolution, + mean ΔE00), between the target and the composite
              saved IN the delivered PSD (hash-bound), per component
              (E.component_boxes: top-level groups and top-level layers, N6;
              components < 0.1% of the canvas not measured) and on the whole screen
              (no alignment). Block SSIM < 0.80 or ΔE00 > 10, review SSIM < 0.95 or
              ΔE00 > 5; a text component (type layers > 50% of it) is never blocked
              by SSIM: ΔE00 or an OCR mismatch blocks it (OCR required). M2: when
              briefs/export.json declares fidelity_mode "redraw" for the layout
              (_fidelity.fidelity_mode) the block floor is SSIM < 0.45 / ΔE00 > 25;
              rec.fidelity_mode says which mode and where it was read. The RGB
              whole-image SSIM is kept only for the identity checks below.
              A separate render ({path, sha256}), when given, must match
              that composite on EVERY component and on the whole screen
              (SSIM >= render_min_ssim) - a render that differs in one card is not
              of this PSD. Reported per-component numbers must name measured
              components and agree with the measurement.
  editability psd_report.<layout>.editability.trials[]: a real edit made in
              Photoshop and saved. Each trial gives component, property
              (fill/color, text, size, position), before/after images and
              after_psd {path, sha256} (the PSD saved after the edit). The gate
              compares the layer trees of the delivered PSD and after_psd with
              psd-tools: same layers (path, kind), outside the component nothing
              changed (visibility, opacity, blend, bbox within bbox_tolerance_px),
              inside it the named property changed. The after image must match the
              composite saved in after_psd and the before image the delivered
              composite; outside the component region the two composites are equal
              (mean ΔE00 <= outside_max_delta_e and >= outside_min_equal_fraction of
              pixels within it). The component is one shape/type layer (or a group
              holding one) with its own bbox < component_max_canvas_ratio of the
              canvas; a name matching several layers is ambiguous.
              C3 (review 3):
              - the component must be visible with opacity > 0 in the delivered
                PSD, ancestors included, and so must every layer whose property
                changed, before and after (else EDIT_COMPONENT_HIDDEN);
              - in a fill/text trial nothing else may change inside the component:
                visibility, opacity, fill opacity, blend, layer style (effects),
                bbox beyond bbox_tolerance_px, raster/Smart Object content, text in
                a fill trial, fill in a text trial (else EDIT_EXTRA_CHANGES);
              - a solid fill counts as changed only when the two colours differ by
                ΔE00 >= fill_min_color_delta;
              - a fill trial is measured on the alpha mask of the layer(s) whose
                fill changed (mask_delta_e, alpha >= 128, before or after), not on
                the component bbox: ΔE00 >= min_region_delta_e. A text trial needs
                OCR to read expected_text, after_psd to hold it, and a change on
                the type layer's mask. The bbox mean (measured_delta_e) is still
                what a reported region_delta_e_mean is compared with.

  verdict     per component one final verdict, all checks together
              (component_verdicts: {name: {verdict pass|review|block, reasons,
              similarity}}): block when the component is below floor, has a
              CUT_EDGE (a long pixel-straight edge in the composite that the
              approved demo does not have: an opaque rectangular crop, _cut_edges;
              in redraw mode only on a square-cut opaque raster side of the PSD),
              or a layer in it / placed over it fails a structural check
              (SO_OPAQUE_RECT_CROP, RASTER_OVER_SHAPE, HIDDEN_TYPE_LAYER, and
              truncated_by_mask codes when params.instance_groups is given);
              a layer maps to the component whose group path holds it, else to
              the components its bbox overlaps by >= 50% (either way). review
              only without a blocker; needs_review never names a blocked
              component (user, 04/12: a square cut is never "review").

A report JSON without a kit has no files to measure: it is never accepted
(evidence_unverifiable); declared negatives in it are still believed.
Context entries whose name is a kit-relative path (contains "/") mount an
external file into the kit (e.g. a corpus PSD as export/delivery/PSD/x.psd).

Thresholds set here and NOT yet decided by the user (chưa được người dùng chốt),
all in EVIDENCE_DEFAULTS unless noted:
  fidelity_report_tolerance 0.01    |reported - measured| component SSIM allowed
  render_min_ssim 0.98              external render vs the PSD composite, per
                                    component and whole screen (B3)
  target_max_screen_ssim 0.999      target at least this close to the composite /
                                    render is the render itself
  container_canvas_ratio 0.9        a top-level group covering >= 90% of the canvas
                                    is a container: its children are components
  after_min_ssim 0.98               trial after image vs after_psd composite and
                                    before image vs delivered composite (screen and
                                    region SSIM)
  before_max_delta_e 2.0            before image vs delivered composite in the region
  delta_e_tolerance_abs 1.0 / _rel 0.10  |reported - measured| trial ΔE allowed
  outside_max_delta_e 2.0           outside the component: mean ΔE00 and per-pixel
                                    "equal" limit
  outside_min_equal_fraction 0.99   share of outside pixels within that limit
  component_max_canvas_ratio 0.5    a trial component is one part, not the screen
  bbox_tolerance_px 2               Photoshop re-save moves vector bboxes by 1 px
  fill_min_color_delta 10.0         ΔE00 between the solid fill colours before/after
                                    (C3; same level as min_region_delta_e)
  trial_min_component_overlap 0.5   share of a reported trial bbox on the component
  min_trials 1                      valid trials needed per layout
  required_trial_kinds fill, text   decided by the user (M6, 04/12); a floor that
                                    params can extend but never lower
  ocr_min_confidence 0.6            OCR of the text trial
  mask alpha 128 (_layer_mask)      alpha level that counts as "the layer draws here"
  OCR padding max(8, h/2) and max(16, h) px around the text region (_measure_trial)
Shared with other gates (_psd_evidence / _fidelity): the fidelity metric and its
thresholds are M1 / M2 (decided by the user 04/12/2026); min_region_delta_e 10.0
is SX-117, proposed and NOT decided.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import OrderedDict
from pathlib import Path
from typing import Any

import numpy as np

from . import _psd_doc as D
from . import _psd_evidence as E
from . import _cut_edges as CE
from . import _fidelity as F

PSD_FORMATS = ("screen_psd", "components_psd")
SPRITE_FORMATS = ("ui_kit", "sprites_png")     # sprites_png: the same sprites without the assembled demo (K1, D4)
KNOWN_FORMATS = PSD_FORMATS + SPRITE_FORMATS
REPORT_NAMES = ("psd_report", "delivery_report", "brief", "fidelity_report", "sprite_report")
PSD_EXT = (".psd", ".psb")

EVIDENCE_DEFAULTS = {
    "fidelity_report_tolerance": 0.01,   # |reported - measured| SSIM allowed
    "render_min_ssim": 0.98,             # external render vs the PSD composite, per component
    "target_max_screen_ssim": 0.999,     # target this close to the render = the render itself
    "after_min_ssim": 0.98,              # trial after image vs the composite saved in after_psd
    "delta_e_tolerance_abs": 1.0,        # |reported - measured| ΔE allowed: max(abs, rel * measured)
    "delta_e_tolerance_rel": 0.10,
    "before_max_delta_e": 2.0,           # trial "before" must be the delivered composite in the region
    "outside_max_delta_e": 2.0,          # after vs before outside the component region: mean ΔE00
    "outside_min_equal_fraction": 0.99,  # ... and share of pixels with ΔE00 <= outside_max_delta_e
    "component_max_canvas_ratio": 0.5,   # a trial component is one part, not the screen
    "bbox_tolerance_px": 2,              # Photoshop re-save moves vector bboxes by 1 px
    "fill_min_color_delta": 10.0,        # ΔE00 between the solid fill colours before/after (C3)
    "trial_min_component_overlap": 0.5,  # share of a reported trial bbox inside the component
    "container_canvas_ratio": 0.9,
    "min_trials": 1,
    "ocr_min_confidence": 0.6,
}

# Sprite gates run on every delivered PNG (B4). Set-level gates get all PNGs.
SPRITE_FILE_GATES = ("sprite.trim_margin", "sprite.canvas_multiple_of_4", "sprite.alpha_specks",
                     "sprite.opaque_background", "sprite.nineslice_roundtrip", "sprite.key_spill")
SPRITE_SET_GATES = ("sprite.near_duplicate_masters",)


def _is_sprite_file(rel: str) -> bool:
    r = "/" + rel.replace("\\", "/").lower()
    # demo/: assembled screens; masks/: sprite masks made from the approved plan (`front`), not sprites
    return r.endswith(".png") and "/demo/" not in r and "/masks/" not in r


def _is_psd_file(rel: str) -> bool:
    return rel.lower().endswith(PSD_EXT)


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
        # N5: formats = union of params and what the kit declares; a difference is reported.
        declared = E.declared_formats(self.brief, self.delivery)
        given = params.get("formats")
        given = [str(f) for f in given] if isinstance(given, list) else []
        sources = declared + ([given] if given else [])
        self.formats = list(dict.fromkeys(f for src in sources for f in src))
        self.formats_conflict = None
        if len({frozenset(s) for s in sources}) > 1:
            self.formats_conflict = {"declared": declared, "params": given or None}
        if not self.formats and self.psd_report and self.kit is None:
            self.formats = ["screen_psd"]

    @property
    def json_only(self) -> bool:
        return self.kit is None

    def unsupported_formats(self) -> list[str]:
        return [f for f in self.formats if f not in KNOWN_FORMATS]

    # ---- what was delivered ----------------------------------------------
    def files(self) -> list[str]:
        if self.kit:
            return self.kit.on_disk()
        return [str(f) for f in (self.delivery or {}).get("files") or []]

    def listed_files(self) -> list[str] | None:
        files = (self.delivery or {}).get("files") if isinstance(self.delivery, dict) else None
        if not isinstance(files, list):
            return None
        # an entry is a path, or {"path", "sha256", ...} (gui.delivery_report/2, design 3.5.10)
        names = [f if isinstance(f, str) else f.get("path") if isinstance(f, dict) else None for f in files]
        return [E.Kit.norm(f) for f in names if isinstance(f, str)]

    def delivery_listing(self) -> dict:
        """B5: delivered files not in the report list, listed files not delivered."""
        if not self.kit:
            return {"unlisted": [], "missing": []}
        disk = set(self.files())
        listed = self.listed_files()
        if listed is None:
            return {"unlisted": [], "missing": [], "listed": None}
        return {"unlisted": sorted(disk - set(listed)), "missing": sorted(set(listed) - disk), "listed": listed}

    def undeclared_formats(self) -> dict:
        """B5: delivered PSD/PNG files whose format the kit did not declare."""
        out = {}
        if not self.kit:
            return out
        files = self.files()
        if any(_is_psd_file(f) for f in files) and not any(f in PSD_FORMATS for f in self.formats):
            out["psd"] = [f for f in files if _is_psd_file(f)][:20]
        if any(_is_sprite_file(f) for f in files) and not any(f in SPRITE_FORMATS for f in self.formats):
            out["png"] = [f for f in files if _is_sprite_file(f)][:20]
        return out

    def psd_layouts(self) -> list[str]:
        if self.kit:
            stems = [E.layout_of_file(f) for f in self.files() if _is_psd_file(f)]
            stems += [E.layout_of_file(f) for f in self.listed_files() or [] if _is_psd_file(f)]
            for src in (self.delivery, self.brief):
                if isinstance(src, dict) and isinstance(src.get("layouts"), list):
                    stems += [str(x) for x in src["layouts"]
                              if not any(E.match_layout(str(x), s) for s in stems)]
            return list(dict.fromkeys(stems))
        files = [f for f in self.files() if _is_psd_file(f)]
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
            if _is_psd_file(f) and E.layout_of_file(f) == layout:
                return self.kit.path(f)
        return None

    def background_choice(self) -> str | None:
        b = self.brief or {}
        choice = b.get("background") or ((b.get("psd") or {}).get("background") if isinstance(b.get("psd"), dict) else None)
        # v2 briefs keep the form's answer under psd.background (ask/normalize/export.py)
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
        for name in ("brief", "delivery", "psd_report", "sprite_report"):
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


def _lab_delta_map(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    from skimage.color import deltaE_ciede2000, rgb2lab

    return deltaE_ciede2000(rgb2lab(before / 255.0), rgb2lab(after / 255.0))


def _lab_delta(before: np.ndarray, after: np.ndarray) -> float:
    return float(_lab_delta_map(before, after).mean())


class _LRU(OrderedDict):
    def __init__(self, size: int):
        super().__init__()
        self.size = size

    def get_or(self, key, make):
        if key in self:
            self.move_to_end(key)
            return self[key]
        val = make()
        self[key] = val
        while len(self) > self.size:
            self.popitem(last=False)
        return val


_IMG_CACHE = _LRU(12)
_MEASURE_CACHE = _LRU(64)   # bounded (review 2, Nhỏ): measurements keyed by file hashes


def _img(f: Path, sha: str) -> np.ndarray:
    return _IMG_CACHE.get_or(sha, lambda: E.load_rgb(f))


def composite(doc: D.Doc) -> np.ndarray | None:
    """The composite Photoshop saved in the PSD (Maximize Compatibility), RGB,
    or None when the file carries none. Never re-rendered by psd-tools."""
    def make():
        try:
            if not doc.psd.has_preview():
                return None
            arr = np.asarray(doc.psd.topil().convert("RGB"))
        except Exception:
            return None
        return arr if arr.shape[:2] == (doc.height, doc.width) else None
    return _IMG_CACHE.get_or(("composite", doc.sha256), make)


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
# approved target (B1)
# ---------------------------------------------------------------------------
def approved_images(ctx: Ctx, layout: str) -> dict:
    """Approved image sha256s for the screen of `layout`. A v2 kit (kit.json or
    approvals/): from the signed ledger only, gui.ask.approvals. An old kit:
    read with data.approval_record's reader. A record with any approval_record code
    (hash mismatch, snapshot missing, status conflict N11...) gives none."""
    from . import _data_common as DC
    from . import data as DG

    out: dict[str, Any] = {"screens": {}, "shas": []}
    if not ctx.kit:
        return out
    root = ctx.kit.root
    from ..ask import approvals as AP

    if AP.is_ledger_kit(root):
        # v2 kit (review 3, C2): only signed ledger records count. Files in
        # style/approvals/ and demos.json fields are ignored. The layout is
        # matched by name; a screen is matched only through the explicit
        # screen <-> layout map of briefs/export.json (no prefix guessing).
        out["source"] = "approvals/ledger.jsonl"
        eff = AP.effective(root)
        out["ledger_ok"], out["ledger_codes"] = eff["ok"], eff["codes"]
        names = [layout]
        brief = ctx.brief if isinstance(ctx.brief, dict) else {}
        for src in brief.get("sources") or []:
            if isinstance(src, dict) and src.get("layout") == layout and isinstance(src.get("screen"), str):
                names.append(src["screen"])
        shas: list[str] = []
        for i, name in enumerate(dict.fromkeys(names)):
            got = AP.approved_for(root, name, eff=eff)
            recs = [r for r in got["approved"]
                    if i == 0 or (r["subject"].get("layout") is None and r["subject"]["id"] == name)]
            if i == 0:
                # user 06/12: the PSD is measured against the assembled screen they approved on the
                # sprite review page. Only the whole-screen record counts (subject id == the layout),
                # never a component's crop.
                screen = AP.approved_for(root, name, kinds=("sprite_review",), eff=eff)
                assembled = [r for r in screen["approved"] if r["subject"].get("id") == name]
                recs = recs + assembled
                out["assembled"] = sorted({a["sha256"] for r in assembled for a in r["approved"]})
                # Luồng 09/12: the page shows the assembly with amber frames; the clean assembly it was drawn
                # from (proven byte for byte, psd/qa.clean_of_marked) is the approved image the PSD is measured on
                from ..psd import qa as PQ

                clean = [c for r in assembled for a in r["approved"]
                         if (c := PQ.clean_of_marked(ctx.kit, name, a))]
                if clean:
                    out["assembled"] = sorted(set(out["assembled"]) | {c["sha256"] for c in clean})
                    recs = recs + [{"id": r["id"], "approved": clean} for r in assembled]
            mine = sorted({a["sha256"] for r in recs for a in r["approved"]})
            out["screens"][name] = {"codes": got["codes"], "approved_sha256": mine,
                                    "approval_ids": [r["id"] for r in recs]}
            shas += mine
        out["shas"] = sorted(set(shas))
        return out
    screens = [s for s in DG._known_screens(root, root) if E.match_layout(s, layout)]
    shas: list[str] = []
    for s in screens:
        codes, det = DG._approval_one(root, root, s)
        rec: dict[str, Any] = {"codes": codes}
        if not codes:
            got = []
            demos = DC.load_json_opt(root / "briefs" / "mockup" / "demos.json") or {}
            for e in demos.get("screens") or []:
                if isinstance(e, dict) and e.get("screen") == s and e.get("approved_sha256") \
                        and det.get("approved_image_sha256") == e.get("approved_sha256"):
                    got.append(e["approved_sha256"])
            brief = DC.load_json_opt(root / "briefs" / "mockup" / f"{s}.json") or {}
            if isinstance(brief, dict) and brief.get("approved_concept") and brief.get("approved_sha256"):
                f = root / str(brief["approved_concept"])
                if f.is_file() and D.file_sha(f) == brief["approved_sha256"]:
                    got.append(brief["approved_sha256"])
            snaps = root / "style" / "approvals" / s
            if snaps.is_dir():
                got += [D.file_sha(f) for f in sorted(snaps.iterdir()) if f.is_file()
                        and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
            rec["approved_sha256"] = sorted(set(got))
            shas += got
        out["screens"][s] = rec
    out["shas"] = sorted(set(shas))
    return out


# ---------------------------------------------------------------------------
# fidelity, re-measured on the composite saved in the delivered PSD (B1, B3)
# ---------------------------------------------------------------------------
def _measure_fidelity(ctx: Ctx, doc: D.Doc, layout: str, fid: Any, p: dict, th: dict) -> dict:
    res: dict[str, Any] = {"measured": False, "missing": [], "unbound": [], "stale": []}
    block = fid if isinstance(fid, dict) else {}
    refs = {"target": _resolve(ctx, block, "target")}
    rr = _ref(block, "render")
    if rr[0] or rr[1]:
        refs["render"] = _resolve(ctx, block, "render")
    for k, r in refs.items():
        if r["status"] != "ok":
            res[r["status"]].append(k)
        res[f"{k}_ref"] = r.get("ref")
    comp = composite(doc)
    if comp is None:
        res["composite_missing"] = True
    reported0 = E.component_scores(block)
    if reported0:   # names are checked even when nothing can be measured
        known = E.component_boxes(doc, p["container_canvas_ratio"])
        unknown = sorted(set(reported0) - set(known))
        if unknown:
            res["unknown_components"] = unknown
    if "target" in res["missing"] or comp is None:
        return res
    t = refs["target"]
    target = _img(t["file"], t["sha256"])

    # B1: the target is the approved demo of this screen, not the render.
    appr = approved_images(ctx, layout)
    res["approval"] = appr
    res["target_approved"] = t["sha256"] in appr["shas"]
    if target.shape[:2] != (doc.height, doc.width):
        res["target_size_mismatch"] = {"canvas": [doc.width, doc.height], "target": list(target.shape[1::-1])}
        return res
    key = ("fid", doc.sha256, t["sha256"], p["container_canvas_ratio"])

    def measure():
        boxes = E.component_boxes(doc, p["container_canvas_ratio"])
        return (boxes, F.evaluate(target, comp, boxes, doc), E.screen_ssim(target, comp),
                F.measure_screen(target, comp), E.native_structure(target, comp, boxes, E.native_keys(doc, boxes)))

    # M1 (user, 04/12/2026): one shared metric, _fidelity; the RGB screen SSIM is
    # only the identity check "the target is the render".
    boxes, ev, screen, screen_m1, native = _MEASURE_CACHE.get_or(key, measure)
    res["native_structure"] = native
    measured = ev["measures"]
    res["screen_ssim"] = round(screen, 4)
    res["screen_m1"] = screen_m1
    same = [why for why, hit in (("target sha256 equals the render", "render" in refs and
                                  refs["render"].get("sha256") == t["sha256"]),
                                 ("target equals the PSD composite", screen >= p["target_max_screen_ssim"]
                                  and t["sha256"] not in (appr.get("assembled") or [])))
            if hit]

    # B3: an external render must be the composite of this PSD on every component.
    r = refs.get("render")
    if r is not None and r["status"] in ("ok", "unbound", "stale"):
        render = _img(r["file"], r["sha256"])
        if render.shape != comp.shape:
            res["render_not_of_psd"] = {"why": "render size differs from the PSD canvas",
                                        "canvas": [doc.width, doc.height], "render": list(render.shape[1::-1])}
        else:
            rk = ("render", doc.sha256, r["sha256"], p["container_canvas_ratio"])
            per, full = _MEASURE_CACHE.get_or(rk, lambda: (E.identity_components(render, comp, boxes),
                                                           E.screen_ssim(render, comp)))
            low = {k: round(v, 4) for k, v in per.items() if v < p["render_min_ssim"]}
            res["render_vs_psd_composite"] = {"screen": round(full, 4), "min_component": round(min(per.values()), 4)
                                              if per else None}
            if low or full < p["render_min_ssim"]:
                res["render_not_of_psd"] = {"why": "render differs from the composite saved in the PSD",
                                            "components_below": low, "screen": round(full, 4),
                                            "min": p["render_min_ssim"]}
            if r.get("sha256") != t["sha256"]:
                rs = _MEASURE_CACHE.get_or(("rt", r["sha256"], t["sha256"]),
                                           lambda: E.screen_ssim(render, target) if render.shape == target.shape else 0.0)
                if rs >= p["target_max_screen_ssim"] and t["sha256"] not in (appr.get("assembled") or []):
                    same.append("target equals the render")   # an approved assembled screen may look the same
    if same:
        res["target_is_render"] = same
    if not measured:
        res["no_components"] = True
        return res
    res["measured"] = True
    res["fidelity_metric"] = F.describe(th, th.get("source", ""))
    res["thresholds"] = th
    res["components"] = {k: round(v["ssim"], 4) for k, v in measured.items()}
    res["component_measures"] = F.public_measures(measured)
    res["text_components"] = ev["texts"]
    res["skipped_small"] = ev["skipped"]
    # Cut edges (user, 04/12): a square crop pasted over the shape blocks the
    # component whatever its score (_cut_edges; thresholds chưa được người dùng chốt).
    cfg = dict(p.get("cut_edge") or CE.settings({}).items())
    ck = ("cut", doc.sha256, t["sha256"], p["container_canvas_ratio"], tuple(sorted(cfg.items())))
    res["cut_edges"] = _MEASURE_CACHE.get_or(ck, lambda: CE.scan(comp, target, boxes, cfg))
    text_boxes = [list(x.bbox) for x in doc.layers if x.kind == "type" and x.visible and not x.is_group]
    res["cut_edges"], res["cut_edges_in_live_text"] = CE.outside_live_text(res["cut_edges"], text_boxes)
    if th.get("mode") == "redraw":
        # redraw (M2): a redrawn screen has straight edges the demo lacks; only an
        # edge on a square-cut opaque raster side of this PSD is a cut (structural
        # evidence, _cut_edges.structural_split); the rest is listed, not blocking.
        res["cut_edges"], res["cut_edges_unconfirmed"] = CE.structural_split(doc, res["cut_edges"], cfg)
        res["cut_edge_structure"] = "redraw: CUT_EDGE only on a square-cut opaque raster side of the PSD"
    g = E.metric_lists(E.component_verdicts(res["component_measures"], th, None, ev["texts"], native=native))
    sv, _, sblock = F.judge(screen_m1, th)
    if sblock:
        g["below_floor"]["(screen)"] = {"ssim": screen_m1["ssim"], "delta_e": screen_m1["delta_e"]}
    elif sv == "review":
        g["needs_review"]["(screen)"] = {"ssim": screen_m1["ssim"], "delta_e": screen_m1["delta_e"]}
    res.update(g)
    reported = E.component_scores(block)
    res["reported"] = reported is not None
    if reported:
        unknown = sorted(set(reported) - set(measured))
        if unknown:
            res["unknown_components"] = unknown
        tol = p["fidelity_report_tolerance"]
        mism = {k: {"reported": v, "measured": round(measured[k]["ssim"], 4)} for k, v in reported.items()
                if k in measured and abs(v - measured[k]["ssim"]) > tol}
        if mism:
            res["report_mismatch"] = mism
    return res


# ---------------------------------------------------------------------------
# editability trials, re-measured against the PSD saved after the edit (B2)
# ---------------------------------------------------------------------------
REQUIRED_TRIAL_KINDS = ("fill", "text")  # M6: every delivered PSD, cannot be lowered

TRIAL_PROPERTIES = {
    "fill": ("fill", "fill_color", "color", "colour", "solid_fill"),
    "text": ("text", "content", "contents", "label"),
    "size": ("size", "scale", "resize", "width", "height"),
    "position": ("position", "move", "offset", "translate"),
}


def trial_objects(doc: D.Doc, max_ratio: float = 0.5) -> set[str]:
    """The kinds of edit trial the PSD has something for (Đ3): "fill" when a visible shape layer with a
    solid colour fill is smaller than `max_ratio` of the canvas (the trial rule: a component is one part,
    never the background), "text" when a visible type layer exists."""
    from psd_tools.constants import Tag

    out = set()
    for x in doc.layers:
        if not x.visible or x.is_group:
            continue
        if x.kind == "type":
            out.add("text")
        elif x.kind == "shape" and D.area(x.bbox) < max_ratio * doc.width * doc.height:
            try:
                if x.layer.tagged_blocks.get_data(Tag.SOLID_COLOR_SHEET_SETTING) is not None:
                    out.add("fill")
            except (AttributeError, KeyError):
                pass
    return out


def _property_kind(prop: Any) -> str | None:
    p = str(prop or "").strip().lower()
    for kind, names in TRIAL_PROPERTIES.items():
        if p in names:
            return kind
    return None


def find_component(doc: D.Doc, name: str) -> tuple[D.L | None, str | None]:
    """(layer, None) or (None, "unknown" | "ambiguous"). An exact path wins;
    otherwise the layer name must be unique in the file."""
    hits = [x for x in doc.layers if x.path == name]
    if not hits:
        hits = [x for x in doc.layers if x.name == name]
    if not hits:
        return None, "unknown"
    if len(hits) > 1:
        return None, "ambiguous"
    return hits[0], None


def _descendants(doc: D.Doc, g: D.L) -> list[D.L]:
    pref = g.parents + [g.name]
    return [y for y in doc.layers if y.z > g.z and y.parents[:len(pref)] == pref]


def _component_problem(doc: D.Doc, x: D.L, max_ratio: float) -> str | None:
    members = [x] + (_descendants(doc, x) if x.is_group else [])
    if not any(m.kind in ("shape", "type") for m in members if not m.is_group):
        return f"{x.path} is not a shape/type layer (or a group holding one): {x.kind}"
    b = D.inter(x.bbox, doc.canvas)
    ratio = D.area(b) / float(doc.width * doc.height)
    if D.area(b) <= 0:
        return f"{x.path} has no bbox on the canvas"
    if ratio >= max_ratio:
        return f"{x.path} covers {ratio:.2f} of the canvas (>= {max_ratio}): not one component"
    return None


def _canon(v: Any, depth: int = 0) -> Any:
    """A psd-tools descriptor as plain, comparable values (str() of a
    descriptor carries object addresses, so two equal styles never compare
    equal). Floats are rounded to 4 decimals (Photoshop re-saves them)."""
    if depth > 30:
        return "..."
    if v is None or isinstance(v, (bool, int, str, bytes)):
        return v
    if isinstance(v, float):
        return round(v, 4)
    items = getattr(v, "items", None)
    if callable(items):
        try:
            body = tuple((_canon(k, depth + 1), _canon(x, depth + 1)) for k, x in items())
        except Exception:
            body = repr(type(v))
        return (type(v).__name__, _canon(getattr(v, "classID", None), depth + 1), body)
    if isinstance(v, (list, tuple)) or (hasattr(v, "__iter__") and hasattr(v, "__len__")
                                        and not hasattr(v, "__attrs_attrs__")):
        try:
            return tuple(_canon(x, depth + 1) for x in v)
        except Exception:
            return repr(type(v))
    fields = getattr(v, "__attrs_attrs__", None)
    if fields is not None:
        return (type(v).__name__,) + tuple((f.name, _canon(getattr(v, f.name, None), depth + 1)) for f in fields)
    val = getattr(v, "value", None)
    if val is not None and val is not v:
        return (type(v).__name__, _canon(val, depth + 1))
    return (type(v).__name__, repr(v) if " at 0x" not in repr(v) else None)


def _fill_of(x: D.L):
    from psd_tools.constants import Tag

    try:
        tb = x.layer.tagged_blocks
    except Exception:
        return None
    for tag in (Tag.SOLID_COLOR_SHEET_SETTING, Tag.GRADIENT_FILL_SETTING, Tag.PATTERN_FILL_SETTING):
        try:
            d = tb.get_data(tag)
        except Exception:
            d = None
        if d is not None:
            return _canon(d)
    return None


def _fill_rgb(x: D.L):
    from psd_tools.constants import Tag

    try:
        d = x.layer.tagged_blocks.get_data(Tag.SOLID_COLOR_SHEET_SETTING)
        c = d[b"Clr "]
        return [float(c[b"Rd  "]), float(c[b"Grn "]), float(c[b"Bl  "])]
    except Exception:
        return None


def _text_of(x: D.L):
    try:
        return str(x.layer.text)
    except Exception:
        return None


def _bbox_close(a, b, tol: int) -> bool:
    return all(abs(int(u) - int(v)) <= tol for u, v in zip(a, b))


def _fill_opacity(x: D.L):
    try:
        return int(x.layer.fill_opacity)
    except Exception:
        return None


def _effects_sig(x: D.L):
    """The layer-style descriptor (lfx2/lmfx) as text, or None when it has none."""
    from psd_tools.constants import Tag

    try:
        tb = x.layer.tagged_blocks
    except Exception:
        return None
    for tag in (Tag.OBJECT_BASED_EFFECTS_LAYER_INFO, Tag.OBJECT_BASED_EFFECTS_LAYER_INFO_V1,
                Tag.OBJECT_BASED_EFFECTS_LAYER_INFO_V0):
        try:
            d = tb.get_data(tag)
        except Exception:
            d = None
        if d is not None:
            return _canon(d)
    return None


def _content_sig(x: D.L):
    """Pixel content of a raster leaf: the Smart Object's embedded bytes, or the
    layer's own pixels. None for shapes/type (compared by fill/text)."""
    try:
        if x.kind == "smartobject":
            data = x.layer.smart_object.data
            return hashlib.sha256(data).hexdigest() if data else None
        if x.kind == "pixel":
            im = x.layer.topil()
            return hashlib.sha256(im.tobytes()).hexdigest() if im is not None else None
    except Exception:
        return "unreadable"
    return None


def fill_delta_e(ra, rb) -> float:
    """CIEDE2000 between two solid fill colours (RGB 0..255)."""
    a = np.asarray(ra, float).reshape(1, 1, 3)
    b = np.asarray(rb, float).reshape(1, 1, 3)
    return float(_lab_delta_map(a, b)[0, 0])


def _own_changes(a: D.L, b: D.L) -> list[str]:
    """Layer attributes that a fill/text trial must leave alone."""
    diffs = []
    if a.visible != b.visible:
        diffs.append("visibility")
    if a.opacity != b.opacity:
        diffs.append("opacity")
    if _fill_opacity(a) != _fill_opacity(b):
        diffs.append("fill opacity")
    if a.blend != b.blend:
        diffs.append("blend")
    if a.fx != b.fx or _effects_sig(a) != _effects_sig(b):
        diffs.append("effects")
    return diffs


def compare_trees(before: D.Doc, after: D.Doc, comp: D.L, kind: str, p: dict) -> dict:
    """Layer-tree diff of the delivered PSD and the PSD saved after the edit.

    C3 (review 3): in a fill/text trial the only change allowed inside the
    component is the named property of its layers. Any other change inside it
    (visibility, opacity, fill opacity, blend, effects, bbox beyond
    bbox_tolerance_px, raster/Smart Object content, text in a fill trial, fill
    in a text trial) is listed in `extra_changes`. A fill counts as changed only
    when the two solid colours differ by ΔE00 >= fill_min_color_delta (a
    gradient/pattern fill: any change). `property_layers` are the layers whose
    property changed (their alpha is where the trial is measured)."""
    tol = int(p["bbox_tolerance_px"])
    out: dict[str, Any] = {"outside_changes": [], "property_changed": False, "changes": [],
                           "extra_changes": [], "property_layers": [], "hidden_property_layers": []}
    if (before.width, before.height) != (after.width, after.height):
        out["structure"] = "canvas size differs"
        return out
    if len(before.layers) != len(after.layers):
        out["structure"] = f"layer count {len(before.layers)} -> {len(after.layers)}"
        return out
    inside = {comp.z} | ({d.z for d in _descendants(before, comp)} if comp.is_group else set())
    pref = comp.parents
    ancestors = {x.z for x in before.groups() if pref[:len(x.parents) + 1] == x.parents + [x.name]}
    strict = kind in ("fill", "text")

    def extra(layer: D.L, what: list[str], **kw) -> None:
        out["extra_changes"].append({"layer": layer.path, "changed": what, **kw})

    def prop(a: D.L, b: D.L, **kw) -> None:
        out["property_changed"] = True
        out["property_layers"].append(a.z)
        out["changes"].append({"layer": a.path, **kw})
        if not (a.visible and a.opacity > 0 and b.visible and b.opacity > 0):
            out["hidden_property_layers"].append(a.path)

    for a, b in zip(before.layers, after.layers):
        if a.path != b.path or a.kind != b.kind or a.is_group != b.is_group:
            out["structure"] = f"layer {a.path} ({a.kind}) -> {b.path} ({b.kind})"
            return out
        diffs = []
        if a.visible != b.visible:
            diffs.append("visibility")
        if a.opacity != b.opacity:
            diffs.append("opacity")
        if a.blend != b.blend:
            diffs.append("blend")
        moved = not _bbox_close(a.bbox, b.bbox, tol)
        if a.z in inside:
            if diffs:
                out["changes"].append({"layer": a.path, "changed": diffs})
            if strict:
                own = _own_changes(a, b)
                if own:
                    extra(a, own)
            if a.is_group:
                continue
            fa, fb = (_fill_of(a), _fill_of(b)) if a.kind == "shape" else (None, None)
            ta, tb_ = (_text_of(a), _text_of(b)) if a.kind == "type" else (None, None)
            fill_moved = fa != fb
            text_moved = ta is not None and tb_ is not None and ta != tb_
            if strict and a.kind in ("pixel", "smartobject") and _content_sig(a) != _content_sig(b):
                extra(a, ["content"])
            if kind == "fill" and a.kind == "shape":
                ra, rb = _fill_rgb(a), _fill_rgb(b)
                if fill_moved:
                    de = fill_delta_e(ra, rb) if ra and rb else None
                    if de is None or de >= p["fill_min_color_delta"]:
                        prop(a, b, fill=[ra, rb] if ra and rb else "changed",
                             fill_delta_e00=round(de, 2) if de is not None else None)
                    else:
                        out["changes"].append({"layer": a.path, "fill": [ra, rb], "fill_delta_e00": round(de, 2),
                                               "below": p["fill_min_color_delta"]})
                if moved:
                    out["outside_changes"].append({"layer": a.path, "changed": ["bbox (fill trial)"],
                                                   "before": list(a.bbox), "after": list(b.bbox)})
                    extra(a, ["bbox"], before=list(a.bbox), after=list(b.bbox))
            elif kind == "fill":
                if text_moved:
                    extra(a, ["text"], text=[ta, tb_])
                if moved:
                    extra(a, ["bbox"], before=list(a.bbox), after=list(b.bbox))
            elif kind == "text" and a.kind == "type":
                if text_moved:
                    prop(a, b, text=[ta, tb_])
                    out.setdefault("texts_after", []).append(tb_)
                elif moved:   # a changed text may change its own bbox; an unchanged one may not
                    extra(a, ["bbox"], before=list(a.bbox), after=list(b.bbox))
            elif kind == "text":
                if fill_moved:
                    extra(a, ["fill"])
                if moved:
                    extra(a, ["bbox"], before=list(a.bbox), after=list(b.bbox))
            elif kind == "size" and moved:
                if (a.bbox[2] - a.bbox[0], a.bbox[3] - a.bbox[1]) != (b.bbox[2] - b.bbox[0], b.bbox[3] - b.bbox[1]):
                    out["property_changed"] = True
                    out["changes"].append({"layer": a.path, "bbox": [list(a.bbox), list(b.bbox)]})
            elif kind == "position" and moved:
                out["property_changed"] = True
                out["changes"].append({"layer": a.path, "bbox": [list(a.bbox), list(b.bbox)]})
            continue
        if moved and a.z not in ancestors:
            diffs.append("bbox")
        if diffs:
            out["outside_changes"].append({"layer": a.path, "changed": diffs,
                                           "before": list(a.bbox), "after": list(b.bbox)})
    return out


def _region(before: D.Doc, after: D.Doc, comp: D.L) -> tuple[int, int, int, int]:
    b = comp.bbox
    a = after.layers[comp.z].bbox if comp.z < len(after.layers) else b
    u = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    return D.inter(u, before.canvas)


def _outside_equal(b: np.ndarray, a: np.ndarray, region, p: dict) -> dict:
    """ΔE00 between the two composites outside `region` (only pixels that differ
    are converted; identical pixels have ΔE 0)."""
    mask = np.ones(b.shape[:2], bool)
    x0, y0, x1, y1 = region
    mask[y0:y1, x0:x1] = False
    n = int(mask.sum())
    diff = mask & np.any(b != a, axis=2)
    if not diff.any():
        return {"mean_delta_e": 0.0, "equal_fraction": 1.0, "pixels": n}
    de = _lab_delta_map(b[diff].reshape(-1, 1, 3).astype(float), a[diff].reshape(-1, 1, 3).astype(float)).ravel()
    big = int((de > p["outside_max_delta_e"]).sum())
    return {"mean_delta_e": round(float(de.sum()) / max(n, 1), 3),
            "equal_fraction": round(1.0 - big / max(n, 1), 5), "pixels": n}


def _layer_mask(doc: D.Doc, x: D.L, thr: int = 128) -> np.ndarray:
    """Canvas-size mask of where layer x draws (alpha >= thr; the layer bbox
    when its pixels cannot be rendered)."""
    return doc.mask_in(x, doc.canvas, thr)


def _mask_delta(before: D.Doc, after: D.Doc, zs: list[int], cb: np.ndarray, ca: np.ndarray,
                p: dict) -> tuple[float, int]:
    """Mean ΔE00 between the two composites on the union of the changed layers'
    alpha (before and after). 0 when no layer property changed."""
    if not zs:
        return 0.0, 0
    mask = np.zeros(cb.shape[:2], bool)
    for z in zs:
        mask |= _layer_mask(before, before.layers[z])
        if z < len(after.layers):
            mask |= _layer_mask(after, after.layers[z])
    n = int(mask.sum())
    if n == 0:
        return 0.0, 0
    de = _lab_delta_map(cb[mask].reshape(-1, 1, 3).astype(float), ca[mask].reshape(-1, 1, 3).astype(float))
    return round(float(de.mean()), 2), n


def _measure_trial(ctx: Ctx, doc: D.Doc, t: Any, p: dict, min_de: float) -> dict:
    """status: valid | unverified (cannot be measured) | invalid (measured, not a real edit)."""
    if not isinstance(t, dict):
        return {"status": "unverified", "why": ["trial is not an object"]}
    rec: dict[str, Any] = {"component": t.get("component"), "property": t.get("property")}
    why: list[str] = []
    mismatch: list[str] = []
    comp = None
    name = t.get("component")
    if not name:
        why.append("trial names no component")
    else:
        comp, err = find_component(doc, str(name))
        if err == "unknown":
            why.append("component is not a layer/group of the delivered PSD")
            rec["component_unknown"] = True
        elif err == "ambiguous":
            why.append(f"component name {name!r} matches several layers: give its path")
            rec["component_ambiguous"] = True
        else:
            prob = _component_problem(doc, comp, p["component_max_canvas_ratio"])
            if prob:
                why.append(prob)
                rec["component_invalid"] = True
            elif not comp.visible or comp.opacity <= 0:
                # C3: an edit of a hidden component shows nothing of the delivered PSD.
                rec["component_hidden"] = True
                mismatch.append(f"component {comp.path} is hidden in the delivered PSD "
                                f"(visible={comp.visible}, opacity={comp.opacity}, ancestors included)")
    kind = _property_kind(t.get("property"))
    if kind is None:
        why.append(f"property {t.get('property')!r} is not one of fill/text/size/position")
        rec["property_unsupported"] = True
    refs = {k: _resolve(ctx, t, k) for k in ("before", "after", "after_psd")}
    for k, r in refs.items():
        if r["status"] == "missing":
            why.append(f"{k} missing ({r.get('ref')})")
            if k == "after_psd":
                rec["after_psd_missing"] = True
        elif r["status"] in ("unbound", "stale"):
            rec.setdefault(r["status"], []).append(k)
    comp_before = composite(doc)
    if comp_before is None:
        why.append("delivered PSD has no saved composite")
        rec["composite_missing"] = True
    if why:
        rec.update(status="unverified", why=why)
        return rec
    after_doc = D.load(refs["after_psd"]["file"])
    comp_after = composite(after_doc)
    if comp_after is None or comp_after.shape != comp_before.shape:
        rec.update(status="unverified", why=["after_psd has no saved composite of the canvas size"],
                   composite_missing=True)
        return rec
    b_img = _img(refs["before"]["file"], refs["before"]["sha256"])
    a_img = _img(refs["after"]["file"], refs["after"]["sha256"])
    if b_img.shape != comp_before.shape or a_img.shape != comp_before.shape:
        rec.update(status="unverified", why=["before/after size differs from the PSD canvas"])
        return rec
    exp = t.get("expected_text") if isinstance(t.get("expected_text"), str) and t.get("expected_text") else None
    key = ("trial", doc.sha256, after_doc.sha256, refs["before"]["sha256"], refs["after"]["sha256"],
           comp.z, kind, exp, tuple(sorted(p.items())))

    def measure():
        m: dict[str, Any] = {}
        tree = compare_trees(doc, after_doc, comp, kind, p)
        m["tree"] = tree
        region = _region(doc, after_doc, comp)
        m["region"] = list(region)
        x0, y0, x1, y1 = region
        m["after_vs_after_psd"] = {"screen": round(E.screen_ssim(a_img, comp_after), 4),
                                   "region": round(E.ssim_rgb(a_img[y0:y1, x0:x1], comp_after[y0:y1, x0:x1]), 4)}
        m["before_vs_delivered"] = {"screen": round(E.screen_ssim(b_img, comp_before), 4),
                                    "region_delta_e": round(_lab_delta(b_img[y0:y1, x0:x1].astype(float),
                                                                       comp_before[y0:y1, x0:x1].astype(float)), 2)}
        m["outside"] = _outside_equal(comp_before, comp_after, region, p)
        m["delta_e"] = round(_lab_delta(comp_before[y0:y1, x0:x1].astype(float),
                                        comp_after[y0:y1, x0:x1].astype(float)), 2)
        m["mask_delta_e"], m["mask_pixels"] = _mask_delta(doc, after_doc, tree.get("property_layers") or [],
                                                          comp_before, comp_after, p)
        m["ocr"] = None
        if exp:
            # OCR needs a margin around the glyphs (strokes/shadows reach past the
            # layer bbox): read the region padded by half and by a full text height.
            texts: list[str] | None = []
            for pad in (max(8, (y1 - y0) // 2), max(16, y1 - y0)):
                oy0, oy1 = max(0, y0 - pad), min(doc.height, y1 + pad)
                ox0, ox1 = max(0, x0 - pad), min(doc.width, x1 + pad)
                got = _ocr(comp_after[oy0:oy1, ox0:ox1], p["ocr_min_confidence"])
                if got is None:
                    texts = None
                    break
                texts += [g for g in got if g not in texts]
            m["ocr"] = texts
        return m

    m = _MEASURE_CACHE.get_or(key, measure)
    if exp and m["ocr"] is None:
        _MEASURE_CACHE.pop(key, None)
        rec.update(status="unverified", why=["OCR engine failed on the after composite"])
        return rec
    tree = m["tree"]
    rec.update(region=m["region"], measured_delta_e=m["delta_e"], mask_delta_e=m["mask_delta_e"],
               mask_pixels=m["mask_pixels"], after_vs_after_psd=m["after_vs_after_psd"],
               before_vs_delivered=m["before_vs_delivered"], outside=m["outside"],
               psd_changes=tree.get("changes"), after_psd_sha256=after_doc.sha256)
    if kind in ("fill", "text") and tree.get("extra_changes"):
        rec["extra_changes"] = tree["extra_changes"][:10]
        mismatch.append(f"after_psd changes more than the {kind} inside {comp.path}: "
                        f"{len(tree['extra_changes'])} other change(s)")
    if tree.get("hidden_property_layers"):
        rec["component_hidden"] = True
        mismatch.append(f"the changed layer(s) are hidden: {tree['hidden_property_layers'][:5]}")
    if tree.get("structure"):
        rec["psd_outside_changed"] = True
        mismatch.append(f"after_psd layer tree differs from the delivered PSD: {tree['structure']}")
    if tree["outside_changes"]:
        rec["psd_outside_changed"] = True
        rec["outside_layer_changes"] = tree["outside_changes"][:10]
        mismatch.append(f"after_psd changes {len(tree['outside_changes'])} layer(s) outside the component")
    if not tree.get("structure") and not tree["property_changed"]:
        rec["property_not_changed"] = True
        mismatch.append(f"after_psd does not change the {kind} of {comp.path}")
    av = m["after_vs_after_psd"]
    if av["screen"] < p["after_min_ssim"] or av["region"] < p["after_min_ssim"]:
        rec["after_not_of_psd"] = True
        mismatch.append(f"after image is not the composite saved in after_psd (SSIM {av})")
    bv = m["before_vs_delivered"]
    if bv["screen"] < p["after_min_ssim"] or bv["region_delta_e"] > p["before_max_delta_e"]:
        rec["before_not_of_psd"] = True
        mismatch.append(f"before image is not the delivered PSD composite ({bv})")
    o = m["outside"]
    if o["mean_delta_e"] > p["outside_max_delta_e"] or o["equal_fraction"] < p["outside_min_equal_fraction"]:
        rec["psd_outside_changed"] = True
        mismatch.append(f"pixels outside the component changed ({o})")
    bbox = t.get("bbox")
    if bbox is not None:
        ok_box = isinstance(bbox, list) and len(bbox) == 4 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in bbox)
        if ok_box:
            bb = D.inter(tuple(int(v) for v in bbox), doc.canvas)
            overlap = D.area(D.inter(bb, tuple(m["region"]))) / max(D.area(bb), 1)
            rec["bbox_overlap"] = round(overlap, 3)
            if D.area(bb) <= 0 or overlap < p["trial_min_component_overlap"]:
                mismatch.append(f"reported bbox lies outside component {comp.path} ({overlap:.2f})")
        else:
            mismatch.append("reported bbox is malformed")
    reported = t.get("region_delta_e_mean", t.get("delta_e"))
    de = m["delta_e"]
    if isinstance(reported, (int, float)) and not isinstance(reported, bool):
        tol = max(p["delta_e_tolerance_abs"], p["delta_e_tolerance_rel"] * de)
        rec["reported_delta_e"] = reported
        if abs(reported - de) > tol:
            mismatch.append(f"reported ΔE {reported} != measured {de} (tol {tol:.2f})")
    # C3: a fill trial is measured on the alpha of the layer(s) whose fill changed,
    # not on the bbox of the whole component.
    valid = (m["mask_delta_e"] if kind == "fill" else de) >= min_de
    if kind == "fill" and m["mask_delta_e"] < min_de:
        rec["why"] = [f"ΔE00 on the changed layer's mask {m['mask_delta_e']} < {min_de}"]
    if kind == "text":
        if not exp:
            valid = False
            rec["why"] = ["text trial without expected_text"]
        else:
            joined = " ".join(m["ocr"])
            read_ok = _norm_text(exp) in _norm_text(joined)
            in_psd = any(_norm_text(exp) in _norm_text(x) for x in tree.get("texts_after", []))
            rec.update(expected_text=exp, ocr_measured=joined, ocr_reads_expected=read_ok,
                       psd_text_is_expected=in_psd)
            got = t.get("ocr_after")
            if isinstance(got, str) and (_norm_text(got) == _norm_text(exp)) != read_ok:
                mismatch.append(f"reported ocr_after {got!r} but OCR reads {joined!r}")
            if tree["property_changed"] and not in_psd:
                mismatch.append(f"after_psd text is not {exp!r}")
            valid = read_ok and in_psd and de > 0 and m["mask_delta_e"] > 0
    if mismatch:
        rec.update(status="invalid", mismatch=mismatch)
    elif not valid:
        rec.update(status="invalid", why=rec.get("why") or ["measured change too small" if kind != "text" else
                                                            "OCR does not read the new text"])
    else:
        rec["status"] = "valid"
    return rec


# ---------------------------------------------------------------------------
STATIC_GATES = ("psd.hidden_editable_text", "psd.material_over_shape", "psd.effects_baked",
                "psd.smart_object_crop_only")


def static_run(path: Path, params: dict | None = None) -> tuple[dict, list[dict], bool]:
    """psd-tools checks of a delivered PSD with the decided defaults.

    Returns (failures {gate: codes}, findings, complete): findings are the layers
    each failing gate names ({gate, code, layer, doc, by}); complete is False
    when a gate listed fewer layers than it found (details are capped), so not
    every finding could be attributed to a component. psd.truncated_by_mask
    runs only when params.instance_groups is given (it needs the families)."""
    from . import psd as G

    spec = {"kind": "psd", "path": path}
    params = params or {}
    runs = [("psd.hidden_editable_text", G.hidden_editable_text, {}),
            ("psd.material_over_shape", G.material_over_shape, {}),
            ("psd.effects_baked", G.effects_baked, {}),
            ("psd.smart_object_crop_only", G.smart_object_crop_only, {})]
    if params.get("instance_groups"):
        runs.append(("psd.truncated_by_mask", G.truncated_by_mask, {"instance_groups": params["instance_groups"]}))
    failures, findings, complete = {}, [], True
    for name, fn, gp in runs:
        r = fn(spec, gp)
        if r.ok:
            continue
        failures[name] = r.codes
        d = r.details
        if name == "psd.hidden_editable_text":
            for h in d.get("hidden") or []:
                findings.append({"gate": name, "code": "HIDDEN_TYPE_LAYER", "layer": h["name"]})
            complete &= len(d.get("hidden") or []) >= int(d.get("type_hidden") or 0)
        elif name == "psd.material_over_shape":
            for h in d.get("shapes") or []:
                findings.append({"gate": name, "code": "RASTER_OVER_SHAPE", "layer": h["shape"], "doc": h["doc"],
                                 "by": list(h.get("by") or [])})
            complete &= len(d.get("shapes") or []) >= int(d.get("covered_shapes") or 0)
        elif name == "psd.smart_object_crop_only":
            for c in d.get("crops") or []:
                findings.append({"gate": name, "code": "SO_OPAQUE_RECT_CROP", "layer": c["layer"]})
            complete &= len(d.get("crops") or []) >= int(d.get("opaque_rect_crops") or 0)
        elif name == "psd.truncated_by_mask":
            for c in d.get("cut_at_edge") or []:
                findings.append({"gate": name, "code": "ASSET_CUT_AT_CANVAS_EDGE", "layer": c["layer"]})
            for fam in d.get("families") or []:
                for o in fam.get("outliers") or []:
                    findings.append({"gate": name, "code": "INSTANCE_SIZE_MISMATCH", "layer": o["layer"]})
        # psd.effects_baked judges the whole file: no layer to attribute
    return failures, findings, complete


def static_checks(path: Path) -> dict:
    """psd-tools checks of a delivered PSD with the decided defaults: {gate: codes}."""
    return static_run(path)[0]


def _component_of(doc: D.Doc, boxes: dict, layer_path: str, where: str | None = None) -> list[str]:
    """Components (keys of E.component_boxes) a layer belongs to or lies over:
    the component whose group path is the layer's path or a parent of it;
    otherwise every component its bbox covers >= 50% of, or that covers >= 50%
    of it (a raster placed over a component from outside its group)."""
    if where and where != doc.where:   # a layer of an embedded PSB: use the placed Smart Object
        host = next((x for x, d in doc.embedded() if d.where == where), None)
        if host is None:
            return []
        layer_path = host.path
    # a key is a layer path, maybe with a "#<z>" suffix that made it unique; a component's own name can end in
    # "#<n>" too (card_product#1), so both forms are tried
    keys = [k for k in boxes if any(layer_path == c or layer_path.startswith(c + "/")
                                     for c in {k, re.sub(r"#\d+$", "", k)})]
    if keys:
        deepest = max(k.count("/") for k in keys)       # a nested component, not every group around it
        return [k for k in keys if k.count("/") == deepest]
    x = next((y for y in doc.layers if y.path == layer_path), None)
    if x is None:
        return []
    lb = D.inter(x.bbox, doc.canvas)
    la = D.area(lb)
    if la <= 0:
        return []
    out = []
    for k, b in boxes.items():
        ia = D.area(D.inter(lb, tuple(b)))
        if ia and (ia >= 0.5 * la or ia >= 0.5 * D.area(tuple(b))):
            out.append(k)
    return out


def component_blockers(doc: D.Doc, boxes: dict, cuts: dict, findings: list[dict]) -> tuple[dict, list[dict]]:
    """{component: [reasons]} from cut edges and structural findings, and the
    findings no component could be given (they still fail the layout)."""
    out: dict[str, list[str]] = {}
    for name, es in (cuts or {}).items():
        out.setdefault(name, []).extend(E.cut_edge_reason(e) for e in es)
    unmapped = []
    for f in findings:
        layers = [(f["layer"], f.get("doc"))] + [(b, f.get("doc")) for b in f.get("by") or []]
        hit = False
        for lp, where in layers:
            for k in _component_of(doc, boxes, lp, where):
                role = "" if lp == f["layer"] else f" (over {f['layer']})"
                out.setdefault(k, []).append(f"{f['code']}: {lp}{role} [{f['gate']}]")
                hit = True
        if not hit:
            unmapped.append(f)
    return {k: list(dict.fromkeys(v)) for k, v in out.items()}, unmapped


def assess_psd(ctx: Ctx, params: dict) -> dict:
    floor = float(params.get("floor", E.FIDELITY_DEFAULTS["floor"]))
    review_below = float(params.get("review_below", E.FIDELITY_DEFAULTS["review_below"]))
    brief = ctx.brief if isinstance(ctx.brief, dict) else None
    min_de = float(params.get("min_region_delta_e", E.EDIT_DEFAULTS["min_region_delta_e"]))
    p = {k: type(v)(params.get(k, v)) for k, v in EVIDENCE_DEFAULTS.items()}
    p["cut_edge"] = tuple(sorted(CE.settings(params).items()))   # hashable: p is part of cache keys
    run_static = bool(params.get("static_checks", True))
    psd_map = dict(E.public_items(ctx.psd_report or {}))
    deliv_fid = E.fidelity_entries(ctx.delivery) if ctx.delivery else {}
    fid_map = E.fidelity_entries(ctx.fidelity_report) if ctx.fidelity_report else {}
    source_sha = {s.get("layout"): s.get("sha256") for s in (ctx.brief or {}).get("sources") or []
                  if isinstance(s, dict) and s.get("layout")} if isinstance(ctx.brief, dict) else {}
    out = {}
    for layout in ctx.psd_layouts():
        entry = E.find_for_layout(psd_map, layout)
        entry = entry if isinstance(entry, dict) else None
        rec: dict[str, Any] = {"report_entry": entry is not None}
        fid_sources = [(entry or {}).get("fidelity"), E.find_for_layout(deliv_fid, layout),
                       E.find_for_layout(fid_map, layout)]
        # the QA must be of the export source recorded in the brief (S3: moved here
        # from data.export_quality_report so both gates share one rule)
        want = source_sha.get(layout)
        got = [f.get("source_sha256") or f.get("target_sha256") for f in fid_sources if isinstance(f, dict)]
        wrong = sorted({g for g in got if g and want and g != want})
        if wrong:
            rec["wrong_source"] = {"brief_source_sha256": want, "qa_sha256": wrong}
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
            if reported is not None:
                rec["reported_below_floor"] = E.grade(reported, floor, review_below)["below_floor"]
            out[layout] = rec
            continue
        rec["delivered_file"] = str(path)
        doc = D.load(path)
        claimed = (entry or {}).get("psd_sha256")
        rec["psd_sha256"] = {"claimed": claimed, "actual": doc.sha256}
        rec["hash"] = "unbound" if not claimed else ("ok" if claimed == doc.sha256 else "stale")

        # fidelity: prefer a block that names its target
        fid = next((f for f in fid_sources if isinstance(f, dict) and _ref(f, "target")[0]), fid_sources[0])
        # M2 (user, 04/12/2026): the brief may declare this layout "redraw"
        mode, mode_source = F.fidelity_mode(brief, layout)
        th = {**F.thresholds(mode, params), "source": mode_source}
        rec["fidelity_mode"] = {"mode": mode, "source": mode_source}
        fr = _measure_fidelity(ctx, doc, layout, fid, p, th)
        rec["fidelity"] = fr
        rec["composite_missing"] = bool(fr.get("composite_missing"))
        rec["fidelity_measured"] = (fr["measured"] and "render_not_of_psd" not in fr and not fr["stale"]
                                    and fr.get("target_approved") and not fr.get("target_is_render"))
        if fr["measured"]:
            rec["below_floor"] = fr["below_floor"]
            rec["needs_review"] = fr["needs_review"]

        tr = [_measure_trial(ctx, doc, t, p, min_de) for t in trials]
        rec["trials"] = tr
        rec["valid_trials"] = sum(t["status"] == "valid" for t in tr)
        rec["unverified_trials"] = sum(t["status"] == "unverified" for t in tr)
        for flag in ("trial_mismatch", "component_unknown", "component_ambiguous", "component_invalid",
                     "after_psd_missing", "psd_outside_changed", "property_not_changed", "after_not_of_psd",
                     "before_not_of_psd", "property_unsupported", "extra_changes", "component_hidden"):
            src = "mismatch" if flag == "trial_mismatch" else flag
            rec[f"trial_{flag}" if not flag.startswith("trial_") else flag] = sum(bool(t.get(src)) for t in tr)
        valid_kinds = {_property_kind(t.get("property")) for t in tr if t["status"] == "valid"}
        required = set(REQUIRED_TRIAL_KINDS) | set(p.get("required_trial_kinds") or [])
        # Đ3 (user, 05/12): a kind of trial the PSD has nothing for (no visible solid-fill shape, no
        # visible type layer) is waived and said in the report. Read from the file, never from the caller.
        rec["waived_trial_kinds"] = sorted(required - trial_objects(doc, p["component_max_canvas_ratio"]))
        rec["missing_trial_kinds"] = sorted(required - valid_kinds - set(rec["waived_trial_kinds"]))
        need = p["min_trials"] if required - set(rec["waived_trial_kinds"]) else 0   # Đ3: every kind waived
        rec["editability_verified"] = rec["valid_trials"] >= need and not rec["unverified_trials"] \
            and not any(t["status"] == "invalid" for t in tr) and not rec["missing_trial_kinds"]
        rec["unbound"] = sorted(set(fr["unbound"] + [k for t in tr for k in t.get("unbound", [])]
                                    + (["psd"] if rec["hash"] == "unbound" else [])))
        rec["stale"] = sorted(set(fr["stale"] + [k for t in tr for k in t.get("stale", [])]
                                  + (["psd"] if rec["hash"] == "stale" else [])))
        findings, complete = [], True
        if run_static:
            rec["static_failures"], findings, complete = static_run(path, params)
        # One final verdict per component, all checks together (user, 04/12): a
        # cut edge or a structural error of a layer in / over the component blocks
        # it even when its similarity is in the review band or above.
        boxes = E.component_boxes(doc, p["container_canvas_ratio"])
        blockers, unmapped = component_blockers(doc, boxes, fr.get("cut_edges") or {}, findings)
        scores = fr.get("component_measures") or {} if fr["measured"] else {}
        verdicts = E.component_verdicts(scores, th, blockers, fr.get("text_components") or {},
                                        native=fr.get("native_structure"))
        lists = E.verdict_lists(verdicts)
        rec["component_verdicts"] = verdicts
        rec["blocked_components"] = lists["blocked"]
        rec["cut_edges"] = fr.get("cut_edges") or {}
        if unmapped or not complete:
            rec["structural_unattributed"] = {"findings": unmapped, "details_capped": not complete}
        if fr["measured"]:
            rec["needs_review"] = {k: v for k, v in fr["needs_review"].items() if k not in lists["blocked"]}
        out[layout] = rec
    return out


# ---------------------------------------------------------------------------
# sprites (B4)
# ---------------------------------------------------------------------------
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


def _review_ok(ctx: Ctx, e: dict, pixel_hashes: set[str]) -> tuple[bool, str]:
    """A visual review counts only as a record bound to the preview image that
    was looked at: visual_review {preview {path, sha256}, reviewed_at,
    sprite_sha256?}. The preview must exist with that sha256; when the record
    names the sprite's sha256 it must be the current pixels.
    A kit with an approval ledger (v2) also needs `approval_id`: the signed
    sprite_review answer that showed this preview and binds these bytes
    (gates/sprite_review.signed_review, review 3 S4)."""
    vr = e.get("visual_review")
    if not isinstance(vr, dict):
        return False, "no visual_review record (a boolean is not a review)"
    r = _resolve(ctx, vr, "preview")
    if r["status"] != "ok":
        return False, f"preview image {r['status']}"
    if not vr.get("reviewed_at"):
        return False, "visual_review without reviewed_at"
    s = vr.get("sprite_sha256")
    if s and s not in pixel_hashes:
        return False, "review was of other pixels"
    from ..ask import approvals as AP

    if ctx.kit is not None and AP.is_ledger_kit(ctx.kit.root):
        # v2 kit (review 3, S4): the review must be the user's signed answer on a review page.
        from .sprite_review import signed_review

        ok, why, _ = signed_review(ctx.kit.root, e, pixel_hashes)
        if not ok:
            return False, why
    return True, "ok"


def assess_sprites(ctx: Ctx, params: dict | None = None) -> dict:
    """SX-049 / B4: every delivered sprite passes the sprite gates (run here on the
    file), has a QA entry bound to its current pixels and a bound visual review."""
    from . import get as get_gate

    params = params or {}
    pngs = [f for f in ctx.files() if _is_sprite_file(f)]
    rep = (ctx.sprite_report or {}).get("elements") if isinstance(ctx.sprite_report, dict) else None
    res: dict[str, Any] = {"report": rep is not None, "sprites": len(pngs), "missing": [], "stale": [],
                           "not_reviewed": [], "gate_failures": {}, "gates_run": []}
    paths = []
    for f in pngs:
        p = ctx.kit.path(f) if ctx.kit else None
        if p is not None and p.is_file():
            paths.append((f, p))
    sprite_params = params.get("sprite_params") if isinstance(params.get("sprite_params"), dict) else {}
    for gname in SPRITE_FILE_GATES:
        fn = get_gate(gname)
        if fn is None:
            res["gate_failures"].setdefault("(gates)", {})[gname] = ["GATE_MISSING"]
            continue
        res["gates_run"].append(gname)
        for f, p in paths:
            r = fn({"kind": "png", "path": p}, dict(sprite_params.get(gname) or {}))
            if not r.ok:
                res["gate_failures"].setdefault(f, {})[gname] = r.codes
    if len(paths) >= 2:
        for gname in SPRITE_SET_GATES:
            fn = get_gate(gname)
            if fn is None:
                res["gate_failures"].setdefault("(gates)", {})[gname] = ["GATE_MISSING"]
                continue
            res["gates_run"].append(gname)
            r = fn({"kind": "png_set", "path": [p for _, p in paths]}, dict(sprite_params.get(gname) or {}))
            if not r.ok:
                res["gate_failures"].setdefault("(set)", {})[gname] = {"codes": r.codes, "details": {
                    k: v for k, v in r.details.items() if k in ("near_pairs", "per_screen")}}
    if rep is None:
        return res
    by_hash = {}
    for name, e in rep.items():
        if isinstance(e, dict) and e.get("pixel_sha256"):
            by_hash[e["pixel_sha256"]] = (name, e)
    for f, p in paths:
        hashes = _pixel_hashes(p)
        hit = next((by_hash[h] for h in hashes if h in by_hash), None)
        stem = Path(f).stem
        if hit is None:
            named = [k for k in rep if Path(k).name == stem]
            (res["stale"] if named else res["missing"]).append(f)
            continue
        ok, why = _review_ok(ctx, hit[1], hashes)
        if not ok:
            res["not_reviewed"].append({"file": f, "why": why})
    return res
