"""Build the screen PSD of one layout in the selected Photoshop (plan P3, design 6.4 step 1-3).

    ops (psd/ops.py) -> images written to export/work/<layout>/psd/assets/ -> jsx/build.jsx with
    the ops -> Photoshop saves export/work/<layout>/psd/<layout>.partial.psd and a check PNG ->
    renamed to <layout>.psd only when the script reports ok -> psd-tools reads the tree back ->
    the static gates (psd.*) run on that file.

Nothing is trusted from the script's own counts: the tree and the gates are read from the saved
file. A run that fails leaves no <layout>.psd behind. Problems the ops found (a font that cannot
be found, `front` above its `over`, an empty source) stop the build before Photoshop starts.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np

from . import ops as O

JSX = Path(__file__).parent / "jsx" / "build.jsx"
FONTS_JSX = Path(__file__).parent / "jsx" / "fonts.jsx"
STATIC_GATES = ("psd.hidden_editable_text", "psd.material_over_shape", "psd.effects_baked",
                "psd.smart_object_crop_only", "psd.truncated_by_mask",
                "psd.art_source", "psd.font_fallback", "psd.window_not_clipped")
BLOCKING = ("FONT_NOT_FOUND", "FONT_UNREADABLE", "FRONT_NOT_BELOW_OVER", "SO_SOURCE_EMPTY")


def work_dir(layout: str) -> str:
    return f"export/work/{layout}/psd"


def _png(arr: np.ndarray) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(arr), "RGBA").save(buf, "PNG")
    return buf.getvalue()


def _resolve(ops: list[dict], files: dict[str, str]) -> list[dict]:
    """Ops with every `asset` name replaced by the absolute path of its PNG (what build.jsx places)."""
    out = []
    for op in ops:
        op = dict(op)
        if "asset" in op:
            op["file"] = files[op.pop("asset")]
        if "children" in op:
            op["children"] = _resolve(op["children"], files)
        out.append(op)
    return out


def script(plan: dict) -> str:
    return JSX.read_text(encoding="utf-8").replace("__PLAN__", json.dumps(plan, ensure_ascii=True))


def tree(psd_path: Path) -> list[dict]:
    """The layer tree of a saved PSD as psd-tools reads it: what the file really holds."""
    from psd_tools import PSDImage

    def walk(group, depth):
        rows = []
        for layer in group:
            row = {"name": layer.name, "kind": layer.kind, "depth": depth, "visible": layer.visible,
                   "clipping": bool(layer.clipping), "mask": bool(layer.has_mask()), "bbox": list(layer.bbox),
                   "effects": [type(e).__name__ for e in layer.effects] if layer.has_effects() else []}
            if layer.kind == "type":
                fonts = [f.get("Name") for f in layer.resource_dict.get("FontSet", [])
                         if str(f.get("Name")) not in ("AdobeInvisFont", "MyriadPro-Regular")]
                row.update(text=layer.text, fonts=[str(f).strip("'") for f in fonts])
            rows.append(row)
            if layer.is_group():
                rows += walk(layer, depth + 1)
        return rows

    return walk(PSDImage.open(psd_path), 0)


def instance_groups(res: dict) -> list[dict]:
    """Facts for psd.truncated_by_mask: each component's placements are the groups named `<c>` or
    `<c>#<n>` (ops name them so); one family per component, so repeats are compared and every
    member is checked for a cut at the canvas edge."""
    import re

    comps = sorted(res["construction"])
    # A component placed over the whole canvas (the background scene, user 06/12) is the screen itself:
    # it ends at every edge by design, it is not cut there (AS94 Shop 07/12: background_world blocked
    # the PSD as ASSET_CUT_AT_CANVAS_EDGE).
    W, H = (float(v) for v in res.get("size") or (0, 0))
    full = {op["name"].split(" | ")[0] for op in _walk(res["ops"]) if op.get("op") == "smart" and op.get("box")
            and W > 0 and [float(v) for v in op["box"]] == [0.0, 0.0, W, H]}
    return [{"regex": "^" + re.escape(c) + r"(#\d+)?$", "measure": "group_bbox", **({"canvas": True} if c in full else {})}
            for c in comps]


def _walk(ops):
    for op in ops:
        yield op
        yield from _walk(op.get("children") or [])


def builder_facts(res: dict) -> dict:
    """What the builder meant, for the gates that check the saved file against it."""
    from ..gates.psd_facts import pixel_sha

    art, fonts, clipped = {}, {}, []
    by_role = {c for c, how in res["construction"].items() if how == "smart_object_by_role"}
    for op in _walk(res["ops"]):
        if op.get("op") == "smart" and op.get("asset") in res["assets"]:
            comp = op["name"].split(" | ")[0]
            if comp in by_role or op.get("mask_polygon"):
                art[op["name"]] = pixel_sha(res["assets"][op["asset"]])
            if op.get("clip"):
                clipped.append(op["name"])
        elif op.get("op") == "text" and op.get("font"):
            fonts[op["name"]] = op["font"]
    return {"art_sources": art, "expected_fonts": fonts, "clipped_layers": clipped}


def facts_for(gate: str, res: dict) -> dict | None:
    f = builder_facts(res)
    return {"psd.truncated_by_mask": {"instance_groups": instance_groups(res)},
            "psd.art_source": {"art_sources": f["art_sources"]},
            "psd.font_fallback": {"expected_fonts": f["expected_fonts"]},
            "psd.window_not_clipped": {"clipped_layers": f["clipped_layers"]}}.get(gate)


def build_layout(kit, layout: str, selected: dict, consent: bool = False, timeout: int = 900,
                 runner=None) -> dict:
    """Build one screen PSD. `selected` is the user's Photoshop ({"path", ...} from the brief);
    `runner(jsx_path, timeout, selected, consent)` defaults to photoshop.run_photoshop (tests pass
    their own). Returns {"ok", "psd", "check", "ops", "tree", "gates", "construction", ...}."""
    from ..runner.run_gate import run_gate
    from ..state import store
    from . import photoshop as PS

    runner = runner or PS.run_photoshop
    known = runner(FONTS_JSX, 120, selected, consent)        # the fonts THIS Photoshop has: choose among them
    if not known.get("ok"):
        return {"ok": False, "code": known.get("code") or "PSD_FONTS_UNREADABLE", "error": known.get("error"),
                "photoshop": known}
    res = O.build_for_kit(kit, layout, photoshop_fonts=set(known.get("fonts") or []))
    blocking = [p for p in res["problems"] if p["code"] in BLOCKING]
    summary = {k: res[k] for k in ("construction", "not_native", "upscaled", "font_substituted", "fonts",
                                   "placeholders_skipped")}
    if blocking:
        return {"ok": False, "code": "PSD_OPS_BLOCKED", "problems": blocking, **summary}

    work = work_dir(layout)
    files = {name: kit.path(f"{work}/assets/{name}.png").resolve().as_posix() for name in res["assets"]}
    partial, final = f"{work}/{layout}.partial.psd", f"{work}/{layout}.psd"
    check = f"{work}/{layout}_check.png"
    plan = {"size": res["size"], "title": layout, "ops": _resolve(res["ops"], files),
            "psd": kit.path(partial).resolve().as_posix(), "check": kit.path(check).resolve().as_posix()}
    jsx_rel = f"{work}/build.jsx"

    def write_inputs(tx):
        for rel in (partial, final, check):
            if kit.path(rel).exists():
                tx.delete(rel)
        for name, arr in res["assets"].items():
            tx.write_bytes(f"{work}/assets/{name}.png", _png(arr))
        tx.write_bytes(jsx_rel, script(plan).encode("utf-8"))
        tx.write_json(f"{work}/ops.json", {k: v for k, v in res.items() if k != "assets"} | {"ops": plan["ops"]})

    store.update(kit, write_inputs, "psd.build.inputs", "export")
    from ..kit import io as kio
    from ..runner import evidence as EV

    started = kio.now()
    result = runner(kit.path(jsx_rel), timeout, selected, consent)
    if not result.get("ok") or not kit.path(partial).is_file():
        return {"ok": False, "code": result.get("code") or "PSD_BUILD_FAILED", "error": result.get("error"),
                "photoshop": result, **summary}

    def keep(tx):                                     # journal what Photoshop wrote; the final name only now
        tx.write_bytes(final, kit.path(partial).read_bytes())
        tx.delete(partial)
        if kit.path(check).is_file():
            tx.write_bytes(check, kit.path(check).read_bytes())
        outs = [final] + ([check] if kit.path(check).is_file() else [])
        rec = EV.append(kit, tx, "ps_build", layout,
                        {"photoshop": selected.get("path"), "app_version": selected.get("version"),
                         "jsx_sha256": kit.sha(jsx_rel)},
                        [jsx_rel, f"{work}/ops.json"] + [f"{work}/assets/{n}.png" for n in sorted(res["assets"])],
                        outs, {"layout": layout}, started)
        built["evidence_id"] = rec["id"]

    built: dict = {}
    store.update(kit, keep, "psd.build.saved", "export")
    psd = kit.path(final)
    gates = {}
    for name in STATIC_GATES:
        r = run_gate(name, {"kind": "psd", "path": psd}, facts=facts_for(name, res))
        gates[name] = {"ok": r.ok, "codes": r.codes}
    return {"ok": all(g["ok"] for g in gates.values()), "psd": final, "check": check, "photoshop": result,
            "evidence_id": built.get("evidence_id"),
            "tree": tree(psd), "gates": gates, **summary}
