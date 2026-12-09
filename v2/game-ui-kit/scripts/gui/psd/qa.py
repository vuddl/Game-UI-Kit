"""QA of a built screen PSD (plan P4, design 6.4 "Render", "Thử sửa", "QA").

    1. choose the trial objects from the saved file itself: one visible solid-fill shape layer
       (fill), one visible type layer (text). A kind with nothing to try is waived (Đ3) - the
       delivery gate decides that again from the file, it is not taken from here.
    2. Photoshop (jsx/trial.jsx) opens COPIES of the PSD: a render of the unchanged file, and one
       edited copy per trial, each saved as PSD (composite stored) + PNG; nothing is saved over it.
    3. every run is a signed line of export/evidence.jsonl (inputs and outputs with sha256).
    4. export/psd_report.json gets this layout's entry (read-modify-write, no self-declared flags:
       the gates measure everything again).
    5. delivery.quality_gate measures it all, with the PSD mounted where it will be delivered
       (export/delivery/PSD/<layout>.psd): fidelity per component (M1) on Photoshop's composite
       against the approved target, the render against the file, and every trial.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import build as B

TRIAL_JSX = Path(__file__).parent / "jsx" / "trial.jsx"
REPORT = "export/psd_report.json"
TRIAL_TEXT = "EDIT 42"


def qa_dir(layout: str) -> str:
    return f"export/work/{layout}/qa"


def _paths(psd_path: Path) -> list[dict]:
    """Every layer with its full group path (what trial.jsx finds layers by)."""
    from psd_tools import PSDImage
    from psd_tools.constants import Tag

    out = []

    def walk(group, prefix):
        for layer in group:
            path = f"{prefix}{layer.name}"
            fill = None
            if layer.kind == "shape":
                try:
                    data = layer.tagged_blocks.get_data(Tag.SOLID_COLOR_SHEET_SETTING)
                    c = data.get(b"Clr ") if data is not None else None
                    if c is not None:
                        fill = [int(round(float(c.get(k)))) for k in (b"Rd  ", b"Grn ", b"Bl  ")]
                except (AttributeError, KeyError, TypeError, ValueError):
                    fill = None
            out.append({"path": path, "kind": layer.kind, "visible": layer.is_visible(), "bbox": list(layer.bbox),
                        "fill": fill, "text": layer.text if layer.kind == "type" else None})
            if layer.is_group():
                walk(layer, path + "/")

    doc = PSDImage.open(psd_path)
    walk(doc, "")
    return out, doc.width * doc.height


def choose_trials(psd_path: Path, max_ratio: float = 0.5) -> list[dict]:
    """[{"kind", "layer", ...}]: the smallest visible solid-fill shape (its colour turned round) and
    the first visible type layer. Names must be unique along the path (trial.jsx refuses otherwise)."""
    rows, area = _paths(psd_path)
    count: dict[str, int] = {}
    for r in rows:
        count[r["path"]] = count.get(r["path"], 0) + 1
    ok = [r for r in rows if r["visible"] and count[r["path"]] == 1]
    out = []
    shapes = [r for r in ok if r["kind"] == "shape" and r["fill"] is not None
              and (r["bbox"][2] - r["bbox"][0]) * (r["bbox"][3] - r["bbox"][1]) < max_ratio * area]
    if shapes:
        s = min(shapes, key=lambda r: (r["bbox"][2] - r["bbox"][0]) * (r["bbox"][3] - r["bbox"][1]))
        rgb = [255 - v for v in s["fill"]]
        if sum(abs(a - b) for a, b in zip(rgb, s["fill"])) < 120:           # mid grey: turn it red instead
            rgb = [230, 40, 40] if s["fill"][0] < 128 else [30, 60, 220]
        out.append({"kind": "fill", "layer": s["path"], "from": s["fill"], "rgb": rgb})
    texts = [r for r in ok if r["kind"] == "type"]
    if texts:
        out.append({"kind": "text", "layer": texts[0]["path"], "from": texts[0]["text"], "text": TRIAL_TEXT})
    return out


MARKED_NAME = "_marked.png"


def clean_of_marked(kit, layout: str, img: dict) -> dict | None:
    """{"path", "sha256"} of the clean assembled screen behind an approved `_marked.png` (Luồng 09/12: the
    sprite page shows the assembly with amber frames and names around the parts a little off the demo, and
    the user approves that picture). The PSD is measured against the clean assembly, never the frames
    (Shop run 09/12: PSD QA took the framed picture as its target). Proven, not assumed: the marked picture
    is drawn again from the clean render of the assemble report and must give the very bytes approved."""
    import hashlib

    from ..export import reviews as RV
    from ..kit import paths

    if not str(img.get("path") or "").endswith("/" + MARKED_NAME):
        return None
    if not hasattr(kit, "read_json_opt"):          # a gate's kit handle: the same folder as a paths.Kit
        from ..kit.errors import GuiError

        try:
            kit = paths.Kit(kit.root)
        except GuiError:
            return None
    report = kit.read_json_opt(paths.ASSEMBLE_REPORT) or {}
    row = (report.get("layouts") or {}).get(layout)
    render = (row or {}).get("render") or {}
    if not render.get("path") or not kit.path(render["path"]).is_file() or kit.sha(render["path"]) != render.get("sha256"):
        return None
    files: dict[str, bytes] = {}
    try:
        RV._marked_render(kit, row, layout, "m", files)
    except (OSError, KeyError, ValueError):
        return None
    if hashlib.sha256(files["m"]).hexdigest() != img.get("sha256"):
        return None
    return {"path": render["path"], "sha256": render["sha256"]}


def approved_screen(kit, layout: str) -> dict | None:
    """{"path", "sha256"} of the assembled screen the user approved on the sprite review page (user
    06/12: the PSD is measured against it, not the original demo), when the file is still that image."""
    from ..ask import approvals as AP

    got = AP.approved_for(kit.root, layout, kinds=("sprite_review",))
    for rec in sorted(got["approved"], key=lambda r: r["at"], reverse=True):
        if rec["subject"].get("id") != layout:
            continue
        for a in rec.get("approved") or []:
            clean = clean_of_marked(kit, layout, a)
            if clean:
                return clean
            if kit.path(a["path"]).is_file() and kit.sha(a["path"]) == a["sha256"]:
                return {"path": a["path"], "sha256": a["sha256"]}
    return None


def qa_layout(kit, layout: str, selected: dict, consent: bool = False, timeout: int = 900, runner=None) -> dict:
    from ..kit import io as kio
    from ..kit import paths
    from ..runner import evidence as EV
    from ..runner.run_gate import run_gate
    from ..state import store
    from . import photoshop as PS

    runner = runner or PS.run_photoshop
    psd_rel = f"{B.work_dir(layout)}/{layout}.psd"
    if not kit.path(psd_rel).is_file():
        return {"ok": False, "code": "PSD_NOT_BUILT", "psd": psd_rel}
    qd = qa_dir(layout)
    trials = choose_trials(kit.path(psd_rel))
    jobs = [{"name": "render", "kind": "render", "edits": [], "png": f"{qd}/render.png"}]
    for t in trials:
        edit = {"layer": t["layer"], "op": t["kind"]}
        edit.update({"rgb": t["rgb"]} if t["kind"] == "fill" else {"text": t["text"]})
        jobs.append({"name": f"trial_{t['kind']}", "kind": t["kind"], "edits": [edit],
                     "psd": f"{qd}/trial_{t['kind']}.psd", "png": f"{qd}/trial_{t['kind']}.png", "trial": t})
    cfg = {"source": kit.path(psd_rel).resolve().as_posix(),
           "jobs": [{"name": j["name"], "edits": j["edits"], "png": kit.path(j["png"]).resolve().as_posix(),
                     **({"psd": kit.path(j["psd"]).resolve().as_posix()} if j.get("psd") else {})} for j in jobs]}
    jsx_rel = f"{qd}/trial.jsx"
    script = "var CFG = " + json.dumps(cfg, ensure_ascii=True) + ";\n" + TRIAL_JSX.read_text(encoding="utf-8")

    def write_inputs(tx):
        for j in jobs:
            for k in ("png", "psd"):
                if j.get(k) and kit.path(j[k]).exists():
                    tx.delete(j[k])
        tx.write_bytes(jsx_rel, script.encode("utf-8"))

    store.update(kit, write_inputs, "psd.qa.inputs", "export")
    started = kio.now()
    result = runner(kit.path(jsx_rel), timeout, selected, consent)
    made = [j for j in jobs if kit.path(j["png"]).is_file() and (not j.get("psd") or kit.path(j["psd"]).is_file())]
    if not result.get("ok") or len(made) != len(jobs):
        return {"ok": False, "code": result.get("code") or "PSD_QA_RUN_FAILED", "error": result.get("error"),
                "photoshop": result}

    tool = {"photoshop": selected.get("path"), "app_version": result.get("photoshop"),
            "jsx_sha256": kit.sha(jsx_rel)}
    ids: list[str] = []

    def keep(tx):
        for j in jobs:                                     # journal what Photoshop wrote
            for k in ("png", "psd"):
                if j.get(k):
                    tx.write_bytes(j[k], kit.path(j[k]).read_bytes())
        for j in jobs:
            outs = [j["png"]] + ([j["psd"]] if j.get("psd") else [])
            rec = EV.append(kit, tx, "ps_render" if j["kind"] == "render" else f"ps_trial_{j['kind']}", layout,
                            tool, [psd_rel, jsx_rel], outs, {"edits": j["edits"]}, started)
            ids.append(rec["id"])

    store.update(kit, keep, "psd.qa.saved", "export")

    target = approved_screen(kit, layout)
    if target is None:
        return {"ok": False, "code": "PSD_TARGET_NOT_APPROVED", "evidence_ids": ids,
                "message": "Chưa có màn ghép được duyệt ở trang sprite cho layout này: PSD được đo so với màn đó."}
    ops = kit.read_json(f"{B.work_dir(layout)}/ops.json")
    ref = lambda rel: {"path": rel, "sha256": kit.sha(rel)}     # noqa: E731
    entry = {"psd": f"export/delivery/PSD/{layout}.psd", "psd_sha256": kit.sha(psd_rel),
             "layout_sha256": kit.sha(f"{paths.MOCKUPS_DIR}/{layout}.json"),
             "photoshop": {"path": selected.get("path"), "version": result.get("photoshop")},
             "fidelity": {"target": target, "render": ref(jobs[0]["png"])},
             "editability": {"trials": []},
             "construction": ops.get("construction"), "not_native": ops.get("not_native"),
             "fonts": ops.get("font_substituted"), "evidence_ids": ids}
    for j in jobs[1:]:
        t = j["trial"]
        row = {"component": t["layer"], "property": "fill_color" if t["kind"] == "fill" else "text",
               "before": ref(jobs[0]["png"]), "after": ref(j["png"]), "after_psd": ref(j["psd"])}
        if t["kind"] == "text":
            row["expected_text"] = t["text"]
        entry["editability"]["trials"].append(row)

    def report(tx):
        cur = kit.read_json_opt(REPORT) or {"schema": "gui.psd_report/2"}
        cur[layout] = entry
        tx.write_json(REPORT, cur)

    store.update(kit, report, "psd.qa.report", "export")
    spec = {"kind": "kit", "path": kit.root,
            "context": {f"export/delivery/PSD/{layout}.psd": str(kit.path(psd_rel).resolve())}}
    facts = {"instance_groups": B.instance_groups(ops)}
    r = run_gate("delivery.quality_gate", spec, facts=facts)          # formats: the signed export form
    lay = ((r.details or {}).get("psd") or {}).get(layout) or {}
    verdicts = lay.get("component_verdicts") or {}
    blocked = sorted(n for n, v in verdicts.items() if v.get("verdict") == "block")
    review = sorted(n for n, v in verdicts.items() if v.get("verdict") == "review")
    ok = bool(lay.get("fidelity_measured") and lay.get("editability_verified") and lay.get("hash") == "ok"
              and not blocked and not lay.get("below_floor"))
    return {"ok": ok, "layout": layout, "blocked": blocked, "needs_review": review, "trials": trials,
            "valid_trials": lay.get("valid_trials"), "waived_trial_kinds": lay.get("waived_trial_kinds"),
            "missing_trial_kinds": lay.get("missing_trial_kinds"), "fidelity_measured": lay.get("fidelity_measured"),
            "editability_verified": lay.get("editability_verified"), "component_verdicts": verdicts,
            "evidence_ids": ids, "report": REPORT, "target": target,
            "gate_codes": r.codes,
            "gate_details_fidelity": {k: (lay.get("fidelity") or {}).get(k) for k in
                                      ("measured", "target_approved", "target_is_render", "render_not_of_psd",
                                       "stale", "unbound", "composite_missing", "screen_m1")}}        # codes of the whole kit (other layouts, delivery listing): not this layout's
