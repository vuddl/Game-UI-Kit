"""E7 sprites (design 3.3, 6.2): masters -> normalised sprites, 9-slice proposals with
min/max previews, and EVERY sprite gate through the runner.

`export sprites` is the only writer of manifest.json and elements/. A component
whose sprite is blocked by a gate loses that sprite and goes back to masters
(K8). A 9-slice here is only `proposed`; `approved` comes from the review page
(S1) and is read from the signed ledger, never set by this module on its own.
No state sprite (_pressed / _disabled) is ever derived here (K3 / M4).
"""

from __future__ import annotations

import io as _io

from ..gates import data_export as G
from ..kit import io, paths
from ..kit.errors import EXIT_GATE, GuiError
from ..policy import policy as P
from ..runner import retry, specs
from ..runner.run_gate import run_gate
from ..sprite import nineslice as NS
from ..sprite import normalize as N
from ..state import machine, store
from . import masters as M
from . import triage as T


def nineslice_records(kit: paths.Kit, run: dict) -> dict[str, dict]:
    """{element key: the 9-slice answer in force} given by the user in THIS run (signed ledger)."""
    from ..ask import approvals as AP

    out = {}
    for (kind, typ, sid), rec in AP.effective(kit.root)["records"].items():
        if kind == "nineslice" and typ == "element" and (rec.get("binds") or {}).get("run_id") == run["run_id"]:
            out[sid] = rec
    return out


def effective_axes(cid: str, comp: dict, records: dict[str, dict]) -> str:
    """The plan's stretch axes, or none once the user answered "Không dùng 9-slice" (E8)."""
    rec = records.get(specs.element_key(cid, comp))
    if rec is not None and rec["answer"]["value"] == "reject":
        return ""
    return G.axes_of(comp)


def _png(arr) -> bytes:
    from PIL import Image

    buf = _io.BytesIO()
    Image.fromarray(arr, "RGBA").save(buf, "PNG")
    return buf.getvalue()


def _rgb_png(im) -> bytes:
    buf = _io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _master_rgba(kit: paths.Kit, entry: dict | None):
    """The master of a component as an RGBA array, or None (triage tries a stretch on it)."""
    try:
        import numpy as np
        from PIL import Image

        with Image.open(kit.path(entry["path"])) as im:
            return np.asarray(im.convert("RGBA")).copy()
    except Exception:
        return None


def _build(kit: paths.Kit, cid: str, comp: dict, axes: str, master: dict, master_file=None) -> dict:
    """Normalise one master. -> {"png", "nine", "previews", "info"} or {"codes": [...]}.
    `master_file`: another file than the master of the index (a master cut again from an earlier image)."""
    import numpy as np
    from PIL import Image

    with Image.open(master_file or kit.path(master["path"])) as im:
        arr = np.asarray(im.convert("RGBA")).copy()
    largest = G.max_placement(comp)
    smallest, biggest = specs.placement_sizes(comp)
    if axes:
        canvas, border, info = N.compact(arr, axes, largest, smallest)
    else:
        up = 1.0
        if comp.get("role") == "background_scene":
            up = float(P.load().runner("normalize.background_upscale_max_ratio"))
        else:                                    # user 06/12: a sheet of several elements may be drawn a bit smaller
            sheet = ((kit.read_json_opt(paths.PLAN) or {}).get("sheets") or {}).get((comp.get("master") or {}).get("sheet"))
            if isinstance(sheet, dict) and len(sheet.get("components") or []) > 1:
                up = float(P.load().runner("normalize.sheet_upscale_max_ratio"))
        if comp.get("role") == "background_scene":    # user 06/12: cover the screen, cropped around the centre
            (canvas, info), border = N.cover(arr, largest, up), None
        else:
            (canvas, info), border = N.fixed(arr, largest, up), None
    if canvas is None:
        return {"codes": [info["error"]], "info": info}
    out = {"png": _png(canvas), "nine": border, "info": info, "size": [canvas.shape[1], canvas.shape[0]],
           "has_transparency": bool((canvas[..., 3] < 255).any()), "previews": {}}
    out["stretch_axes"] = str(info.get("axes", axes)) if border else ""
    if border:
        low, high = P.load().runner("nineslice.preview_synthetic_scale")
        sizes = NS.preview_sizes(border, [canvas.shape[1], canvas.shape[0]], out["stretch_axes"], smallest, biggest,
                                 float(low), float(high))
        shots = NS.previews(Image.fromarray(canvas, "RGBA"), border, sizes["min"], sizes["max"])
        out["previews"] = {k: _rgb_png(v) for k, v in shots.items()}
        out["preview_sizes"] = sizes
        out["check_sizes"] = [smallest, biggest]                # real placements: what compact checked
    return out


NINE_GATE = "sprite.nineslice_roundtrip"


KEY_GATE = "sprite.key_spill"


_MEASURED = ("size", "max_placement", "content_size", "sprite_over_placement", "aspect", "uniform_run_x", "uniform_run_y")


def own_hues(kit: paths.Kit, cid: str) -> list[list[int]] | None:
    """The hue families (bins) the approved screen shows for `cid` itself (user 07/12): the crop of its
    largest placement with the boxes of the components the plan draws above it cleared, measured the
    way sprite.composite_parts measures the sprite. None when the plan or the screen cannot be read."""
    import numpy as np
    from PIL import Image

    from ..gates import _plan_layers as PLY
    from ..gates._sprite_util import hue_clusters

    plan = kit.read_json_opt(paths.PLAN) or {}
    comp = (plan.get("components") or {}).get(cid)
    if not isinstance(comp, dict) or not comp.get("placements"):
        return None
    place = max(comp["placements"], key=lambda p: p["box"][2] * p["box"][3])
    target = (plan.get("targets") or {}).get(place["layout"]) or {}
    if not target.get("image") or not kit.path(target["image"]).is_file():
        return None
    x, y, w, h = (int(round(v)) for v in place["box"])
    with Image.open(kit.path(target["image"])) as im:
        arr = np.asarray(im.convert("RGBA").crop((x, y, x + w, y + h))).copy()
    box = [float(v) for v in place["box"]]
    for p in PLY.covering(plan, cid, P.load().effective_params("data.component_plan").params):
        if p["layout"] != place["layout"] or [float(v) for v in p["below_box"]] != box:
            continue
        ax, ay, aw, ah = p["above_box"]
        arr[max(0, int(ay - y)):max(0, int(round(ay + ah - y))), max(0, int(ax - x)):max(0, int(round(ax + aw - x))), 3] = 0
    level = float(P.load().effective_params("sprite.composite_parts").params.get("min_part_fraction", 0.10))
    return [list(map(int, c["bins"])) for c in hue_clusters(arr, min_mass=level)]


def _file_gates(kit: paths.Kit, rel, comp: dict, axes: str, nine: dict | None = None,
                key: str | None = None, cid: str | None = None) -> tuple[dict, list[str]]:
    """The per-file sprite gates; for a 9-slice also sprite.nineslice_roundtrip (A3) on
    the sprite and its master; for a master cut from a key background sprite.key_spill (A4).
    `rel`: the sprite, a kit path or a file (a trial build outside the kit); `nine`: {"border",
    "scale", "sizes", "master"} of the sprite; `key`: the key colour removed.
    What sprite.optimal_size measured is kept (`measured`): triage reads it."""
    facts = specs.file_facts(comp, axes)
    ref = own_hues(kit, cid) if cid else None
    if ref is not None:
        facts["sprite.composite_parts"]["reference_hue_bins"] = ref
    results, codes = {}, []
    file = kit.path(rel) if isinstance(rel, str) else rel
    for name in specs.FILE_GATES:
        r = run_gate(name, {"kind": "png", "path": file, "context": {"kit": kit.root}}, facts=facts[name])
        results[name] = {"ok": r.ok, "codes": list(r.codes)}
        if name == T.SIZE_GATE:
            results[name]["measured"] = {k: r.details[k] for k in _MEASURED if k in r.details}
        codes += [c for c in r.codes if c not in codes]
    if nine:
        master = kit.path(nine["master"]) if isinstance(nine["master"], str) else nine["master"]
        r = run_gate(NINE_GATE, {"kind": "pair", "path": [file, master]},
                     facts={"border": nine["border"], "scale": nine["scale"], "sizes": nine["sizes"],
                            "content": nine["content"]})
        results[NINE_GATE] = {"ok": r.ok, "codes": list(r.codes), "roundtrip": r.details.get("roundtrip"),
                              "seam": r.details.get("seam")}
        codes += [c for c in r.codes if c not in codes]
    if key:
        r = run_gate(KEY_GATE, {"kind": "png", "path": file}, facts={"key_color": key})
        results[KEY_GATE] = {"ok": r.ok, "codes": list(r.codes), "spill_px": r.details.get("spill_px")}
        codes += [c for c in r.codes if c not in codes]
    return results, codes


def probe(kit: paths.Kit, cid: str, comp: dict, axes: str, master: dict, master_file=None) -> dict:
    """Build the sprite of a master OUTSIDE the kit and run the per-file gates on it: what
    `export sprites` would say, with nothing written. -> {"codes", "info", "measured"}.
    Used to decide whether a component that waits for a new image really needs one (masters.recover)."""
    import tempfile
    from pathlib import Path

    got = _build(kit, cid, comp, axes, master, master_file)
    if got.get("codes"):
        return {"codes": list(got["codes"]), "info": got.get("info") or {}, "measured": {}}
    info = got["info"]
    with tempfile.TemporaryDirectory(prefix="gui_probe_") as tmp:
        file = Path(tmp) / f"{cid}.png"
        file.write_bytes(got["png"])
        real = str(info.get("axes", "")) if got["nine"] else ""
        nine = ({"border": dict(got["nine"]), "scale": info["scale_exact"], "sizes": got["check_sizes"],
                 "master": master_file or kit.path(master["path"]), "content": info.get("content")}
                if got["nine"] else None)
        gates_, codes = _file_gates(kit, file, comp, real, nine, master.get("key_color"), cid)
    return {"codes": codes, "info": info, "measured": gates_[T.SIZE_GATE].get("measured") or {}}


LAYER_GATE = "sprite.layer_whole"


def layer_facts(kit: paths.Kit, plan: dict, cid: str, index: dict) -> dict | None:
    """Facts of sprite.layer_whole for one component: its box and the components the plan draws above
    it there (box, master file when one exists). None when nothing covers it."""
    from ..gates import _plan_layers as PLY

    cov = PLY.covering(plan, cid, P.load().effective_params("data.component_plan").params)
    if not cov:
        return None
    first = max(cov, key=lambda p: p["below_box"][2] * p["below_box"][3])
    occluders = []
    for p in cov:
        if p["below"] != first["below"] or p["layout"] != first["layout"]:
            continue
        src = specs.source_of(plan, p["above_component"])
        mask = index.get(src, {}).get("path")
        occluders.append({"component": p["above_component"], "box": [float(v) for v in p["above_box"]],
                          "mask": str(kit.path(mask)) if mask and kit.path(mask).is_file() else None})
    return {"box": [float(v) for v in first["below_box"]], "occluders": occluders}


def placement_facts(comp: dict) -> dict:
    """What the size of a sprite depends on in the plan: a changed box rebuilds the sprite (from the same master)."""
    smallest, biggest = specs.placement_sizes(comp)
    return {"min": smallest, "max": biggest}


def _set_gates(kit: paths.Kit, files: dict[str, str], sources: dict) -> tuple[dict, dict[str, list[str]], list[dict]]:
    """Gates over the whole set. -> (results, {component: codes} for per-sprite findings, plan-level problems)."""
    facts = specs.set_facts(sources)
    by_name = {rel.rsplit("/", 1)[-1]: cid for cid, rel in files.items()}
    results, per_comp, plan_level = {}, {}, []
    paths_ = [kit.path(rel) for rel in files.values()]
    if paths_:
        r = run_gate("sprite.truncated_by_mask", {"kind": "png_set", "path": paths_, "context": {"kit": kit.root}},
                     facts=facts["sprite.truncated_by_mask"])
        results[r.gate] = r.summary()
        for row in r.details.get("truncated") or []:
            per_comp.setdefault(by_name.get(row["file"], row["file"]), []).append("TRUNCATED_BY_MASK")
        for name in r.details.get("partial_names") or []:
            per_comp.setdefault(by_name.get(name, name), []).append("PARTIAL_NAME")
        if not r.ok and not per_comp:
            plan_level.append({"gate": r.gate, "codes": r.codes})
    if len(paths_) >= 2:
        r = run_gate("sprite.near_duplicate_masters", {"kind": "png_set", "path": paths_, "context": {"kit": kit.root}},
                     facts=facts["sprite.near_duplicate_masters"])
        results[r.gate] = r.summary()
        # B6: same drawing in other colours is not blocked; the user looks at it (plan / sprite page)
        results[r.gate]["recolor_candidates"] = [
            {"a": by_name.get(p["a"], p["a"]), "b": by_name.get(p["b"], p["b"]), "phash_distance": p["phash_distance"],
             "mean_delta_e": p.get("mean_delta_e")} for p in r.details.get("recolor_candidates") or []]
        if not r.ok:
            pairs = [[by_name.get(p["a"], p["a"]), by_name.get(p["b"], p["b"]), p["phash_distance"]]
                     for p in r.details.get("near_pairs") or []]
            plan_level.append({"gate": r.gate, "codes": r.codes, "near_pairs": pairs,
                               "per_screen": r.details.get("per_screen") or {},
                               "fix": "Hai sprite gần trùng phải dùng chung MỘT master. Cùng cỡ: gộp thành một component "
                                      "layer base trong plan (drafts/plan.json). Cùng hình nhưng HAI CỠ có chủ ý (núm "
                                      "thanh trượt và núm nút gạt): giữ hai component, component có chỗ đặt lớn nhất "
                                      "giữ master, component nhỏ hơn ghi master {\"kind\": \"derived\", \"of\": \"<id lớn "
                                      "hơn>\"} và bỏ khỏi sheet. Rồi nộp lại bằng `export plan`."})
    r = run_gate("sprite.unrequested_states", {"kind": "kit", "path": kit.root},
                 facts=facts["sprite.unrequested_states"])
    results[r.gate] = r.summary()
    if not r.ok:
        plan_level.append({"gate": r.gate, "codes": r.codes, "offenders": r.details.get("offenders"),
                           "fix": "Kit có sprite trạng thái mà form không yêu cầu (M4): bỏ các file đó."})
    return results, per_comp, plan_level


def run(kit: paths.Kit) -> dict:
    state = store.load(kit)
    run_ = machine._active_run(state, "export")
    machine.require_stage(run_, "export", "sprites")
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    index = kit.read_json(paths.MASTERS, "gui.masters/2")["components"]
    units = M.units_of(run_)
    records = nineslice_records(kit, run_)
    comps = specs.sprite_components(plan)
    manifest = kit.read_json_opt(paths.MANIFEST)
    if not isinstance(manifest, dict) or manifest.get("run_id") != run_["run_id"]:
        manifest = {"schema": "gui.manifest/2", "run_id": run_["run_id"], "elements": {}}
    qa = kit.read_json_opt(paths.SPRITE_QA)
    if not isinstance(qa, dict) or qa.get("run_id") != run_["run_id"]:
        qa = {"schema": "gui.sprite_qa/2", "run_id": run_["run_id"], "components": {}, "set": {}}

    writes: dict[str, bytes] = {}
    deletes: list[str] = []
    failed: dict[str, list[str]] = {}
    built: list[str] = []
    seen: dict[str, dict] = {}                                    # what the build and the size gate said (triage)
    keys = {specs.element_key(cid, comp) for cid, comp in comps.items()}
    for key in [k for k in manifest["elements"] if k not in keys]:    # the plan no longer has this component
        entry = manifest["elements"].pop(key)
        deletes.append(entry["file"])
        deletes += list(((entry.get("nine_slice") or {}).get("preview") or {}).values())
    for cid in [c for c in qa["components"] if c not in comps]:
        qa["components"].pop(cid)
    for cid, comp in comps.items():
        unit = units.get(cid)
        key, rel = specs.element_key(cid, comp), specs.element_file(cid, comp)
        if unit is None or unit["status"] not in ("cut", "passed") or cid not in index:
            if key in manifest["elements"]:                       # stopped or waiting again: its sprite is gone
                manifest["elements"].pop(key)
                qa["components"].pop(cid, None)
                deletes.append(rel)
            continue
        axes = effective_axes(cid, comp, records)
        old = manifest["elements"].get(key)
        fresh = (unit["status"] == "passed" and old and old.get("master_sha256") == index[cid]["sha256"]
                 and old.get("axes") == axes and old.get("placement") == placement_facts(comp)
                 and kit.sha(rel) == old.get("pixel_sha256")
                 and (qa["components"].get(cid) or {}).get("sha256") == old.get("pixel_sha256"))
        if fresh:
            continue
        got = _build(kit, cid, comp, axes, index[cid])
        seen[cid] = {"info": got.get("info") or {}, "measured": {}}
        if got.get("codes"):
            failed[cid] = got["codes"]
            qa["components"][cid] = {"element": key, "file": rel, "sha256": None, "axes": axes, "gates": {},
                                     "codes": got["codes"], "verdict": "block", "normalize": got.get("info")}
            manifest["elements"].pop(key, None)
            deletes.append(rel)
            continue
        built.append(cid)
        writes[rel] = got["png"]
        sha = io.sha256_bytes(got["png"])
        entry = {"file": rel, "width": got["size"][0], "height": got["size"][1], "component": cid,
                 "role": specs.gate_role(comp), "plan_role": comp["role"], "layer": comp["layer"],
                 "family": comp["family"], "pixel_sha256": sha, "has_transparency": got["has_transparency"],
                 "source": {"kind": "generated" if index[cid].get("method") in M.GEN_METHODS else "imported",
                            "method": index[cid].get("method"), "request": index[cid].get("request"),
                            "original_name": None},
                 "keep_as_image": False, "derived_from": None, "master_sha256": index[cid]["sha256"], "axes": axes,
                 "placement": placement_facts(comp), "normalize": got["info"]}
        if specs.label_of(comp) and comp["role"] == "lettering":
            entry["label"] = specs.label_of(comp)
        if got["nine"]:
            prev = {k: f"{paths.NINESLICE_DIR}/{cid}/{k}.png" for k in got["previews"]}
            for k, data in got["previews"].items():
                writes[prev[k]] = data
            entry["nine_slice"] = {"status": "proposed", **got["nine"], "canvas_sha256": sha, "preview": prev,
                                   "preview_sizes": got["preview_sizes"], "check_sizes": got["check_sizes"],
                                   "approval_id": None}
        manifest["elements"][key] = entry

    for entry in manifest["elements"].values():                   # S1: approved only by a signed answer for THIS canvas
        ns = entry.get("nine_slice")
        if ns:
            rec = records.get(f"{entry['family']}/{entry['component']}")
            ok = (rec is not None and rec["answer"]["value"] == "approve"
                  and (rec.get("binds") or {}).get("canvas_sha256") == ns["canvas_sha256"])
            ns["status"], ns["approval_id"] = ("approved", rec["id"]) if ok else ("proposed", None)

    def write(tx: store.Tx) -> None:
        for rel in deletes:
            tx.delete(rel)
        for rel, data in writes.items():
            if kit.sha(rel) != io.sha256_bytes(data):
                tx.write_bytes(rel, data)
        tx.write_json(paths.MANIFEST, manifest)

    store.update(kit, write, "export.sprites.write", "export")     # the gates read the files and the manifest

    for cid in built:
        comp = comps[cid]
        rel = specs.element_file(cid, comp)
        entry = manifest["elements"][specs.element_key(cid, comp)]
        ns, norm = entry.get("nine_slice"), entry.get("normalize") or {}
        real = norm.get("axes", "") if ns else ""                 # an axis the round trip refused does not stretch
        nine = ({"border": {k: ns[k] for k in ("left", "right", "top", "bottom")}, "scale": norm["scale_exact"],
                 "sizes": ns["check_sizes"], "master": index[cid]["path"],
                 "content": norm.get("content")}
                if ns else None)
        gates_, codes = _file_gates(kit, rel, comp, real, nine, index[cid].get("key_color"), cid)
        seen[cid]["measured"] = gates_[T.SIZE_GATE].get("measured") or {}
        qa["components"][cid] = {"element": specs.element_key(cid, comp), "file": rel, "sha256": kit.sha(rel),
                                 "axes": effective_axes(cid, comp, records), "stretch_axes": real,
                                 "skipped_axes": norm.get("skipped_axes"), "gates": gates_, "codes": codes,
                                 "verdict": "block" if codes else "pass"}
        if codes:
            failed[cid] = codes
    # M9 (user 05/12): a component the plan draws UNDER another one is whole. Measured on its master
    # (the whole cut-out) at its box, against the shape of every component above it.
    for cid, comp in comps.items():
        if specs.element_key(cid, comp) not in manifest["elements"] or cid in failed or cid not in index \
                or cid not in qa["components"]:
            continue
        facts = layer_facts(kit, plan, cid, index)
        if not facts:
            continue
        r = run_gate(LAYER_GATE, {"kind": "png", "path": kit.path(index[cid]["path"])}, facts=facts)
        qa["components"][cid].setdefault("gates", {})[LAYER_GATE] = {
            "ok": r.ok, "codes": list(r.codes), "baked_by": r.details.get("baked_by") or [],
            "above": [o["component"] for o in facts["occluders"]]}
        if not r.ok:
            failed[cid] = list(r.codes)
            qa["components"][cid]["codes"] = list(r.codes)
            qa["components"][cid]["verdict"] = "block"
    live = {cid: specs.element_file(cid, comps[cid]) for cid in comps
            if specs.element_key(cid, comps[cid]) in manifest["elements"] and cid not in failed}
    # A clean sprite that only the plan blocks belongs to the set too: a near duplicate of it is found
    # now, so the plan is corrected ONCE for both reasons (AS94 trial: the two blue thumbs).
    maybe = {cid: specs.element_file(cid, comps[cid]) for cid in failed
             if specs.element_key(cid, comps[cid]) in manifest["elements"]
             and T.plan_problem(cid, comps[cid], effective_axes(cid, comps[cid], records), failed[cid],
                                (seen.get(cid) or {}).get("info"), (seen.get(cid) or {}).get("measured"))}
    set_results, per_comp, plan_level = _set_gates(kit, {**live, **maybe}, sources)
    for cid, codes in per_comp.items():
        if cid in live or cid in maybe:
            failed[cid] = list(dict.fromkeys(failed.get(cid, []) + codes))
            qa["components"][cid]["codes"] = failed[cid]
            qa["components"][cid]["verdict"] = "block"
    qa["set"] = set_results
    qa["policy_sha256"] = P.load().sha256

    # A clean sprite the PLAN does not describe is not a failed image: no attempt, no new image (triage.py)
    plan_fix: dict[str, dict] = {}
    for cid in list(failed):
        problem = T.plan_problem(cid, comps[cid], effective_axes(cid, comps[cid], records), failed[cid],
                                 (seen.get(cid) or {}).get("info"), (seen.get(cid) or {}).get("measured"),
                                 T.demo_look(kit, plan, cid), master_img=_master_rgba(kit, index.get(cid)))
        if problem:
            plan_fix[cid] = problem
            qa["components"][cid]["plan_fix"] = problem["codes"]
    plan_sha = kit.sha(paths.PLAN)
    rounds_max = T.max_rounds()

    status: dict[str, str] = {}

    def record(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        us = M.units_of(r)
        man = kit.read_json(paths.MANIFEST)
        for cid, codes in failed.items():
            problem = plan_fix.get(cid)
            if problem:
                status[cid] = M.wait_for_plan(us[cid], problem, plan_sha, rounds_max)
            else:
                M.forget_plan_fix(us[cid])
                status[cid] = retry.fail(us[cid], codes, "sprites")
            key = specs.element_key(cid, comps[cid])
            if key in man["elements"]:                            # a blocked sprite is not kept
                entry = man["elements"].pop(key)
                tx.delete(entry["file"])
                for p in ((entry.get("nine_slice") or {}).get("preview") or {}).values():
                    tx.delete(p)
        for cid in live:
            if cid not in failed:
                M.forget_plan_fix(us[cid])
                if us[cid]["status"] == "cut":
                    retry.passed(us[cid])
        tx.write_json(paths.MANIFEST, man)
        tx.write_json(paths.SPRITE_QA, qa)
        if any(status[cid] != "plan_fix" for cid in failed):
            machine.reopen(r, "export", "masters", "sprite bị cổng chặn: " + ", ".join(
                sorted(c for c in failed if status[c] != "plan_fix")))
            r["step"] = "sprite bị cổng chặn, làm lại theo K8"

    store.update(kit, record, "export.sprites", "export")
    waiting = {cid: p for cid, p in plan_fix.items() if status.get(cid) == "plan_fix"}
    again = {cid: codes for cid, codes in failed.items() if cid not in waiting}
    units_now = M.units_of(store.load(kit)["runs"]["export"])
    summary = {"built": built, "passed": sorted(c for c in live if c not in failed),
               "blocked": {cid: {"codes": codes, "status": status.get(cid), "attempts_left": retry.left(units_now.get(cid))}
                           for cid, codes in again.items()},
               "plan_fix": {cid: {"codes": p["codes"], "gate_codes": p["gate_codes"],
                                  "rounds": (units_now[cid].get("plan_fix") or {}).get("rounds")}
                            for cid, p in waiting.items()},
               "set_gates": set_results, "qa": paths.SPRITE_QA}
    if again:
        raise GuiError("SPRITES_BLOCKED", "Có sprite bị cổng kiểm tra chặn: " + ", ".join(
            f"{c} ({', '.join(v)})" for c, v in sorted(again.items())), EXIT_GATE,
            codes=sorted({c for v in again.values() for c in v}), **summary,
            fix="Gọi `export next`: component bị chặn được làm lại theo K8 (lần 2 cùng cách, lần 3 đổi cách)."
                + (" Các component trong `plan_fix` có sprite sạch nhưng plan không khớp: sửa plan, không gen lại."
                   if waiting else ""))
    if waiting:
        problems = list(waiting.values()) + plan_level          # the set problems are plan matters as well
        codes = sorted({c for p in problems for c in p["codes"]})
        machine.set_stage(kit, "export", "sprites", "blocked", reason="sprite sạch nhưng plan không khớp",
                          extra={"codes": codes, "problems": problems},
                          step_text="sprite sạch nhưng plan không khớp: sửa plan, không gen lại")
        raise GuiError("SPRITES_PLAN_FIX", "Sprite sạch nhưng plan không khớp (không gen lại, không tốn lượt thử): "
                       + ", ".join(f"{c} ({', '.join(p['codes'])})" for c, p in sorted(waiting.items())), EXIT_GATE,
                       codes=codes, problems=problems, **summary,
                       fix="Gọi `export next`: action `fix` nêu box / trục giãn đề xuất cho từng component.")
    if plan_level:
        codes = sorted({c for p in plan_level for c in p["codes"]})
        machine.set_stage(kit, "export", "sprites", "blocked", reason="tập sprite bị cổng chặn",
                          extra={"codes": codes, "problems": plan_level}, step_text="tập sprite chưa đạt")
        raise GuiError("SPRITE_SET_BLOCKED", "Tập sprite chưa đạt: " + ", ".join(codes), EXIT_GATE, codes=codes,
                       problems=plan_level, **summary)
    man = kit.read_json(paths.MANIFEST)
    index = kit.read_json(paths.MASTERS)["components"]
    outputs = [paths.SPRITE_QA] + [e["file"] for e in man["elements"].values()] + [
        p for e in man["elements"].values() for p in ((e.get("nine_slice") or {}).get("preview") or {}).values()]
    machine.set_stage(kit, "export", "sprites", "passed",
                      inputs=[paths.PLAN, paths.MASTERS] + [index[e["component"]]["path"] for e in man["elements"].values()],
                      outputs=outputs, extra={"sprites": len(man["elements"])},
                      step_text=f"{len(man['elements'])} sprite đã qua mọi cổng sprite")
    return summary
