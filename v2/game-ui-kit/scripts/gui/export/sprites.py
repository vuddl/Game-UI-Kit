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


def _build(kit: paths.Kit, cid: str, comp: dict, axes: str, master: dict) -> dict:
    """Normalise one master. -> {"png", "nine", "previews", "info"} or {"codes": [...]}."""
    import numpy as np
    from PIL import Image

    with Image.open(kit.path(master["path"])) as im:
        arr = np.asarray(im.convert("RGBA")).copy()
    largest = G.max_placement(comp)
    smallest, biggest = specs.placement_sizes(comp)
    if axes:
        canvas, border, info = N.compact(arr, axes, largest, smallest)
    else:
        (canvas, info), border = N.fixed(arr, largest), None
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


def _file_gates(kit: paths.Kit, rel: str, comp: dict, axes: str, nine: dict | None = None,
                key: str | None = None) -> tuple[dict, list[str]]:
    """The per-file sprite gates; for a 9-slice also sprite.nineslice_roundtrip (A3) on
    the sprite and its master; for a master cut from a key background sprite.key_spill (A4).
    `nine`: {"border", "scale", "sizes", "master"} of the sprite; `key`: the key colour removed."""
    facts = specs.file_facts(comp, axes)
    results, codes = {}, []
    for name in specs.FILE_GATES:
        r = run_gate(name, {"kind": "png", "path": kit.path(rel), "context": {"kit": kit.root}}, facts=facts[name])
        results[name] = {"ok": r.ok, "codes": list(r.codes)}
        codes += [c for c in r.codes if c not in codes]
    if nine:
        r = run_gate(NINE_GATE, {"kind": "pair", "path": [kit.path(rel), kit.path(nine["master"])]},
                     facts={"border": nine["border"], "scale": nine["scale"], "sizes": nine["sizes"],
                            "content": nine["content"]})
        results[NINE_GATE] = {"ok": r.ok, "codes": list(r.codes), "roundtrip": r.details.get("roundtrip"),
                              "seam": r.details.get("seam")}
        codes += [c for c in r.codes if c not in codes]
    if key:
        r = run_gate(KEY_GATE, {"kind": "png", "path": kit.path(rel)}, facts={"key_color": key})
        results[KEY_GATE] = {"ok": r.ok, "codes": list(r.codes), "spill_px": r.details.get("spill_px")}
        codes += [c for c in r.codes if c not in codes]
    return results, codes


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
                               "fix": "Hai sprite gần trùng phải dùng chung MỘT master: gộp thành một component "
                                      "layer base trong plan (drafts/plan.json) rồi nộp lại bằng `export plan`."})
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
                 and old.get("axes") == axes and kit.sha(rel) == old.get("pixel_sha256")
                 and (qa["components"].get(cid) or {}).get("sha256") == old.get("pixel_sha256"))
        if fresh:
            continue
        got = _build(kit, cid, comp, axes, index[cid])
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
                 "normalize": got["info"]}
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
        gates_, codes = _file_gates(kit, rel, comp, real, nine, index[cid].get("key_color"))
        qa["components"][cid] = {"element": specs.element_key(cid, comp), "file": rel, "sha256": kit.sha(rel),
                                 "axes": effective_axes(cid, comp, records), "stretch_axes": real,
                                 "skipped_axes": norm.get("skipped_axes"), "gates": gates_, "codes": codes,
                                 "verdict": "block" if codes else "pass"}
        if codes:
            failed[cid] = codes
    live = {cid: specs.element_file(cid, comps[cid]) for cid in comps
            if specs.element_key(cid, comps[cid]) in manifest["elements"] and cid not in failed}
    set_results, per_comp, plan_level = _set_gates(kit, live, sources)
    for cid, codes in per_comp.items():
        if cid in live:
            failed[cid] = list(dict.fromkeys(failed.get(cid, []) + codes))
            qa["components"][cid]["codes"] = failed[cid]
            qa["components"][cid]["verdict"] = "block"
    qa["set"] = set_results
    qa["policy_sha256"] = P.load().sha256

    status: dict[str, str] = {}

    def record(tx: store.Tx) -> None:
        r = tx.state["runs"]["export"]
        us = M.units_of(r)
        man = kit.read_json(paths.MANIFEST)
        for cid, codes in failed.items():
            status[cid] = retry.fail(us[cid], codes, "sprites")
            key = specs.element_key(cid, comps[cid])
            if key in man["elements"]:                            # a blocked sprite is not kept
                entry = man["elements"].pop(key)
                tx.delete(entry["file"])
                for p in ((entry.get("nine_slice") or {}).get("preview") or {}).values():
                    tx.delete(p)
        for cid in live:
            if cid not in failed and us[cid]["status"] == "cut":
                retry.passed(us[cid])
        tx.write_json(paths.MANIFEST, man)
        tx.write_json(paths.SPRITE_QA, qa)
        if failed:
            machine.reopen(r, "export", "masters", "sprite bị cổng chặn: " + ", ".join(sorted(failed)))
            r["step"] = "sprite bị cổng chặn, làm lại theo K8"

    store.update(kit, record, "export.sprites", "export")
    summary = {"built": built, "passed": sorted(c for c in live if c not in failed),
               "blocked": {cid: {"codes": codes, "status": status.get(cid),
                                 "attempts_left": retry.left(M.units_of(store.load(kit)["runs"]["export"]).get(cid))}
                           for cid, codes in failed.items()},
               "set_gates": set_results, "qa": paths.SPRITE_QA}
    if failed:
        raise GuiError("SPRITES_BLOCKED", "Có sprite bị cổng kiểm tra chặn: " + ", ".join(
            f"{c} ({', '.join(v)})" for c, v in sorted(failed.items())), EXIT_GATE,
            codes=sorted({c for v in failed.values() for c in v}), **summary,
            fix="Gọi `export next`: component bị chặn được làm lại theo K8 (lần 2 cùng cách, lần 3 đổi cách).")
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
