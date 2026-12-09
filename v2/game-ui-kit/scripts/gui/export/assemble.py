"""E9 assemble (design 3.3, 6.2): put every screen back together from the sprites and
live text, and measure it against the approved image, component by component.

The layout is derived from the plan (nobody draws boxes again). Gates, all
through the runner: sprite.nineslice_approved (a 9-slice that the user has not
approved cannot be used, S1), composite.popup_backdrop (T5 / N13) when the
plan has a backdrop, composite.region_fidelity (M1 / M2, cut edges),
layout.same_component_same_size (N8). layout.ads_reserved is not run: an
export plan carries no ad placement to check.

Placeholders (S5): a region the plan declares as drawn on the demo and NOT exported (an ad slot) has
no sprite, so nothing is drawn there: the assembled screen shows the ground (or the panel) under it.
The layout lists it (`placeholders`), composite.region_fidelity leaves its box out of every region,
the flat ground is not sampled from it, and the report lists it per screen. Drawing a labelled box
was not chosen: its straight edges and its label would be content the demo does not have there.

One verdict per component, every check together: `block` (a cut edge, an empty
sprite; for a master that was not generated also missing or added content and
a score below the floor) is never shown to the user as "please look" — the
component goes back to masters (K8); `review` is listed for the sprite review
page; `pass`.

M8 (user, 05/12/2026, after the real AS94 Pause run, "đủ giống, đưa tôi xem"):
a component whose master was GENERATED, cut cleanly (it passed every sprite
gate, or it would not be here) and that differs from the demo only in its
drawing or its place is not blocked and not generated again: the gate returns
`review` with REGION_SHOWN_TO_USER, the report lists it under `shown` with the
reason in plain words, and the sprite review page shows the demo crop next to
the assembled crop. No K8 attempt, no image. What the user answers decides.
A screen with a component that K8 stopped is not assembled and not delivered
(Đ6); it is listed with the reason.
"""

from __future__ import annotations

import io as _io

from ..gates import data_export as G
from ..kit import io, paths
from ..kit.errors import EXIT_GATE, GuiError
from ..layout import model as LM
from ..layout import render as LR
from ..policy import policy as P
from ..runner import retry, specs
from ..runner.run_gate import run_gate
from ..state import machine, store
from . import masters as M
from . import plan as PL

WORK = "export/work/assemble"
_REGION_CODES = ("CUT_EDGE", "SPRITE_EMPTY", "REGION_CONTENT_MISSING", "REGION_CONTENT_ADDED", "REGION_MISALIGNED")


def deliverable(plan: dict, units: dict) -> tuple[list[str], list[dict]]:
    """(layouts whose every component has a sprite, the others with the reason)."""
    ok, out = [], []
    for layout, target in plan["targets"].items():
        bad = []
        for cid, comp in plan["components"].items():
            if comp["role"] in specs.NO_SPRITE_ROLES or layout not in specs.layouts_of(comp):
                continue
            src = specs.source_of(plan, cid)
            unit = units.get(src) or {}
            if unit.get("status") != "passed":
                bad.append({"component": cid, "status": unit.get("status", "pending"),
                            "codes": unit.get("stopped_because") or [], "attempts": retry.history(unit)})
        if bad:
            out.append({"layout": layout, "screen": target["screen"], "components": bad,
                        "reason": "Component không đạt sau các lần thử (K8): " + ", ".join(
                            f"{b['component']} ({', '.join(b['codes']) or b['status']})" for b in bad)})
        else:
            ok.append(layout)
    return ok, out


def _png(im) -> bytes:
    buf = _io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _background(kit: paths.Kit, plan: dict, layout: str) -> tuple[dict, dict[str, bytes], str | None]:
    """(layout background, files to write, parent path for the backdrop gate)."""
    from PIL import Image

    planned = LM.backdrop_of(plan, layout)
    target = plan["targets"][layout]
    if planned is None:
        boxes = [p["box"] for c in plan["components"].values() for p in c["placements"] if p["layout"] == layout]
        boxes += [ph["box"] for ph in PL.placeholders(plan, layout)]      # the ad plate is not the ground
        with Image.open(kit.path(target["image"])) as demo:
            return {"kind": "flat", "color": LR.flat_ground(demo, boxes),
                    "note": "nền phẳng để đo, không phải sprite giao"}, {}, None
    cid, comp = planned
    master = comp["master"]
    parent = plan["targets"][master["parent_layout"]]["image"] if master.get("parent_layout") else master["parent"]["path"]
    with Image.open(kit.path(parent)) as im:
        data = _png(LR.backdrop(im))
    rel = f"backgrounds/{cid}__{layout}.png"
    pol = P.load()
    return ({"kind": "backdrop", "component": cid, "file": rel, "sha256": io.sha256_bytes(data),
             "parent": {"path": parent, "sha256": kit.sha(parent)},
             "dim_opacity": pol.value(LR.BACKDROP_GATE, "dim_opacity"),
             "dim_color": pol.value(LR.BACKDROP_GATE, "dim_color"), "blur": 0}, {rel: data}, parent)


def _box_shift(regs: dict, measures: dict, codes: list[str]) -> list[int] | None:
    """[dx, dy] when a component is blocked ONLY as misaligned and every region of it moved by the same
    whole-pixel offset at scale 1 (the plan box is off, the sprite is not); else None."""
    if codes != ["REGION_MISALIGNED"]:
        return None
    shifts = set()
    for name, r in regs.items():
        if r["verdict"] != "block":
            continue
        align = (measures.get(name) or {}).get("align")
        if not (isinstance(align, (list, tuple)) and len(align) >= 3 and float(align[2]) == 1.0):
            return None
        shifts.add((int(round(float(align[0]))), int(round(float(align[1])))))
    if len(shifts) != 1 or shifts == {(0, 0)}:
        return None
    return list(next(iter(shifts)))


_SHOWN = ("REGION_MISALIGNED", "REGION_CONTENT_MISSING", "REGION_CONTENT_ADDED")


def shown_reasons(regs: dict, measures: dict) -> list[str]:
    """M8: why a clean regenerated component is shown to the user, in plain words, one line per region."""
    out = []
    for name, r in regs.items():
        if "REGION_SHOWN_TO_USER" not in r["reasons"]:
            continue
        codes = [c for c in _SHOWN if any(x.startswith(c) for x in r["reasons"])]
        m = measures.get(name) or {}
        align = m.get("align") if isinstance(m.get("align"), (list, tuple)) and len(m.get("align")) >= 3 else None
        parts = []
        if "REGION_MISALIGNED" in codes and align:
            dx, dy, scale = float(align[0]), float(align[1]), float(align[2])
            off = int(round(max(abs(dx), abs(dy))))
            parts.append(f"lệch vị trí khoảng {off} px so với demo (ngang {dx:+.0f}, dọc {dy:+.0f} px"
                         + (f", cỡ lệch {abs(scale - 1) * 100:.1f}%" if scale != 1.0 else "") + ")")
        elif "REGION_MISALIGNED" in codes:
            parts.append("lệch vị trí so với demo")
        if "REGION_CONTENT_MISSING" in codes:
            parts.append("vẽ lại khác nét: ít chi tiết / đường nét hơn demo")
        if "REGION_CONTENT_ADDED" in codes:
            parts.append("vẽ lại khác nét: nhiều chi tiết / đường nét hơn demo")
        if "REGION_MISALIGNED" in codes and "vẽ lại khác nét" not in " ".join(parts) and (r.get("ssim") or 1) < 0.8:
            parts.append("vẽ lại khác nét")
        score = f"độ giống {r['ssim']:.2f}" if r.get("ssim") is not None else ""
        if r.get("delta_e") is not None:
            score += f", lệch màu ΔE {r['delta_e']:.1f}"
        out.append(f"{name}: " + "; ".join(parts or ["vẽ lại khác nét"]) + (f" ({score.strip(', ')})" if score else ""))
    return out


def undeclared_clips(plan: dict, layouts) -> list[dict]:
    """Placements of the run's layouts whose `clip` names no mask of their layout while their box lies
    inside the screen (plans approved before `masks` existed: real run Shop 07/12)."""
    out = []
    for cid, comp in plan["components"].items():
        for n, p in enumerate(comp.get("placements") or []):
            if not p.get("clip") or p.get("layout") not in layouts:
                continue
            names = {m.get("name") for m in plan.get("masks") or [] if isinstance(m, dict) and m.get("layout") == p["layout"]}
            W, H = plan["targets"][p["layout"]]["size"]
            x, y, w, h = p["box"]
            if p["clip"] not in names and x >= 0 and y >= 0 and x + w <= W and y + h <= H:
                out.append({"layout": p["layout"], "component": cid, "placement": n, "clip": p["clip"],
                            "codes": ["CLIP_MASK_UNDECLARED"],
                            "fix": f"Khai vùng nhìn thấy {p['clip']!r} ở `masks` của plan: "
                                   f'{{"layout": "{p["layout"]}", "name": "{p["clip"]}", "box": [x, y, w, h]}} '
                                   "(đo trên demo chỗ item cuối bị cắt), giữ box đầy đủ của item; nộp lại bằng "
                                   "`export plan`. Không gen lại ảnh."})
    return out


def empty_sprites(kit: paths.Kit, manifest: dict, keys: list[str]) -> dict[str, float]:
    """{element key: share of visible pixels} of the sprites that show (almost) nothing: a component
    that is absent from the assembled screen is a hard block, never "please look" (M8)."""
    import numpy as np
    from PIL import Image

    pol = P.load()
    alpha_min, share_min = int(pol.runner("assemble.visible_alpha_min")), float(pol.runner("assemble.min_visible_share"))
    out = {}
    for key in keys:
        entry = manifest["elements"].get(key)
        if entry is None or not kit.path(entry["file"]).is_file():
            continue                                       # SPRITE_MISSING is reported by the render
        with Image.open(kit.path(entry["file"])) as im:
            a = np.asarray(im.convert("RGBA"))[..., 3]
        share = float((a >= alpha_min).mean())
        if share < share_min:
            out[key] = round(share, 4)
    return out


def _codes_of(reasons: list[str]) -> list[str]:
    return list(dict.fromkeys(r.split(":", 1)[0].strip() for r in reasons if r.split(":", 1)[0].strip() in _REGION_CODES))


def run(kit: paths.Kit) -> dict:
    state = store.load(kit)
    run_ = machine._active_run(state, "export")
    machine.require_stage(run_, "export", "assemble")
    from ..runner import approval as A

    A.require_brief(kit, run_)                  # A2: the fidelity_mode the gates read is the one the user sent
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    units = M.units_of(run_)
    layouts, not_delivered = deliverable(plan, units)

    def blocked(code: str, message: str, codes: list[str], **more):
        machine.set_stage(kit, "export", "assemble", "blocked", reason=message,
                          extra={"codes": codes, "problems": more.get("problems") or []}, step_text=message)
        return GuiError(code, message, EXIT_GATE, codes=codes, **more)

    if not layouts:
        raise blocked("NOTHING_DELIVERABLE", "Không còn màn nào đủ sprite để ghép và giao.", ["NOTHING_DELIVERABLE"],
                      not_delivered=not_delivered)
    from . import reviews

    merged = reviews.nine_merged(run_)

    def nine_ok(layouts_now: list[str]):
        r = run_gate("sprite.nineslice_approved", {"kind": "kit", "path": kit.root}, facts={"layouts": layouts_now})
        if r.ok or not merged:
            return r
        # Luồng (08/12): in a merged run the 9-slice is answered on the sprite page, AFTER this preview; a
        # proposed one may be drawn here. Every other fault (stale canvas, no preview, no data) still blocks.
        left = {k: [m for m in v if m != "status 'proposed'"] for k, v in (r.details.get("elements") or {}).items()}
        left = {k: v for k, v in left.items() if v}
        used = [u for u in r.details.get("used_in_layouts") or []
                if u.get("issue") != "not approved" or u.get("element") in left]
        if left or used:
            return r
        from ..gates import GateResult

        return GateResult.passed(proposed_for_review=sorted((r.details.get("elements") or {})))

    # The approvals first; the layouts that use a 9-slice once they are this run's (AS94 Shop 07/12: the last
    # run's layout drew panel_catalog as a 9-slice, which the panel merged with its title no longer is).
    r = nine_ok([])
    if not r.ok:
        raise blocked("NINESLICE_NOT_APPROVED", "Có 9-slice chưa được người dùng duyệt nên chưa được dùng (S1).",
                      r.codes, problems=[{"gate": r.gate, "elements": r.details.get("elements"),
                                          "used_in_layouts": r.details.get("used_in_layouts")}],
                      fix="Gọi `export next`: trang duyệt 9-slice phải được người dùng trả lời trước.")

    unmasked = undeclared_clips(plan, layouts)
    if unmasked:
        # user 07/12: a clip inside the screen needs the visible area it names (`masks`), or the full item is
        # drawn over its neighbours and judged against the demo there. A plan fix: no image, no attempt.
        raise blocked("ASSEMBLE_BLOCKED", "Plan có clip chưa khai vùng mask: " + ", ".join(
                          sorted({p["clip"] for p in unmasked})), ["CLIP_MASK_UNDECLARED"], problems=unmasked)

    report = {"schema": "gui.assemble/2", "run_id": run_["run_id"], "layouts": {}, "components": {},
              "not_delivered": not_delivered, "policy_sha256": P.load().sha256}
    writes: dict[str, bytes] = {}
    docs: dict[str, dict] = {}
    parents: dict[str, str] = {}
    for layout in layouts:
        bg, files, parent = _background(kit, plan, layout)
        writes.update(files)
        if parent:
            parents[layout] = parent
        docs[layout] = LM.build(plan, layout, manifest, bg, run_["run_id"])
    deletes = [f"{paths.MOCKUPS_DIR}/{d['layout']}.json" for d in not_delivered] + [
        f"{paths.MOCKUPS_DIR}/render/{d['layout']}.png" for d in not_delivered]

    def write_bg(tx: store.Tx) -> None:
        for rel in deletes:
            tx.delete(rel)
        for rel, data in writes.items():
            if kit.sha(rel) != io.sha256_bytes(data):
                tx.write_bytes(rel, data)

    store.update(kit, write_bg, "export.assemble.background", "export")
    renders: dict[str, bytes] = {}
    infos = {}
    for layout, doc in docs.items():
        image, infos[layout] = LR.render(kit, doc, manifest)
        renders[layout] = _png(image)

    work: dict[str, bytes] = {}               # box lists for layout.same_component_same_size (fixed components only)
    same_size: dict[tuple[str, str], str] = {}
    for layout, doc in docs.items():
        for cid in dict.fromkeys(i["component"] for i in doc["items"]):
            boxes = {i["name"]: [i["x"], i["y"], i["w"], i["h"]] for i in doc["items"] if i["component"] == cid}
            if len(boxes) >= 2 and not G.axes_of(plan["components"][cid]):
                same_size[(layout, cid)] = rel = f"{WORK}/{layout}/{cid}.boxes.json"
                work[rel] = io.json_bytes({"layout": layout, "component": cid, "boxes": boxes})

    def write(tx: store.Tx) -> None:
        for layout, doc in docs.items():
            tx.write_json(f"{paths.MOCKUPS_DIR}/{layout}.json", doc)
            tx.write_bytes(f"{paths.MOCKUPS_DIR}/render/{layout}.png", renders[layout])
        for rel, data in work.items():
            if kit.sha(rel) != io.sha256_bytes(data):
                tx.write_bytes(rel, data)

    store.update(kit, write, "export.assemble.render", "export")
    r = nine_ok(specs.run_layouts(kit.read_json_opt(paths.PLAN)))
    if not r.ok:
        raise blocked("NINESLICE_NOT_APPROVED", "Có 9-slice chưa được người dùng duyệt nên chưa được dùng (S1).",
                      r.codes, problems=[{"gate": r.gate, "elements": r.details.get("elements"),
                                          "used_in_layouts": r.details.get("used_in_layouts")}],
                      fix="Gọi `export next`: trang duyệt 9-slice phải được người dùng trả lời trước.")

    problems: list[dict] = []                 # layout-level: the plan or a derived file is wrong, a retry cannot fix it
    comp_codes: dict[str, list[str]] = {}
    empty = empty_sprites(kit, manifest, sorted({i["element"] for d in docs.values() for i in d["items"]}))
    for layout, doc in docs.items():
        target = plan["targets"][layout]
        lay_rel, ren_rel = f"{paths.MOCKUPS_DIR}/{layout}.json", f"{paths.MOCKUPS_DIR}/render/{layout}.png"
        row = {"screen": target["screen"], "layout_file": {"path": lay_rel, "sha256": kit.sha(lay_rel)},
               "render": {"path": ren_rel, "sha256": kit.sha(ren_rel)},
               "target": {"path": target["image"], "sha256": target["sha256"]},
               "background": doc["background"], "texts": infos[layout]["texts"], "gates": [], "regions": {},
               "components": {}, "placeholders": doc.get("placeholders") or []}
        report["layouts"][layout] = row
        if infos[layout]["missing"]:
            problems.append({"layout": layout, "codes": ["SPRITE_MISSING"], "items": infos[layout]["missing"]})
        if layout in parents:
            g = run_gate("composite.popup_backdrop", {"kind": "pair", "path": [kit.path(doc["background"]["file"]),
                                                                              kit.path(parents[layout])]})
            row["gates"].append(g.summary())
            if not g.ok:
                problems.append({"layout": layout, "gate": g.gate, "codes": g.codes,
                                 "fix": "Backdrop phải là đúng ảnh parent đã duyệt, cùng kích thước với màn popup."})
        g = run_gate("composite.region_fidelity",
                     {"kind": "pair", "path": [kit.path(ren_rel), kit.path(target["image"])], "layout": layout,
                      "context": {"layout": kit.path(lay_rel), "brief": kit.path(paths.BRIEF_EXPORT)}},
                     facts={"sprite_square_sides": infos[layout]["square_sides"]})
        row["gates"].append(g.summary())
        verdicts = g.details.get("region_verdicts")
        if verdicts is None:
            problems.append({"layout": layout, "gate": g.gate, "codes": g.codes})
            verdicts = {}
        row["fidelity"] = g.details.get("fidelity")
        measures = g.details.get("regions") or {}
        by_comp: dict[str, list[str]] = {}
        for item in doc["items"]:
            by_comp.setdefault(item["component"], []).append(item["name"])
        for cid, names in by_comp.items():
            regs = {}
            for name in names:
                v = verdicts.get(name) or {"verdict": "pass", "reasons": []}
                m = measures.get(name) or {}
                regs[name] = {"verdict": v["verdict"], "reasons": list(v["reasons"]), "ssim": m.get("ssim"),
                              "delta_e": m.get("delta_e"), "box": m.get("box"), "align": m.get("align"),
                              "measured": name in measures}
                key = next(i["element"] for i in doc["items"] if i["name"] == name)
                if key in empty:                           # nothing is drawn: absent, a hard block in every case
                    regs[name]["verdict"] = "block"
                    regs[name]["reasons"] = [f"SPRITE_EMPTY: sprite gần như trong suốt (phần nhìn thấy {empty[key]:.2%})"] \
                        + [r for r in regs[name]["reasons"] if r != "REGION_SHOWN_TO_USER"]
                row["regions"][name] = regs[name]
            reasons = [r for x in regs.values() for r in x["reasons"]]
            verdict = ("block" if any(x["verdict"] == "block" for x in regs.values())
                       else "review" if any(x["verdict"] == "review" for x in regs.values()) else "pass")
            codes = _codes_of(reasons) if verdict == "block" else []
            if (layout, cid) in same_size:
                rel = same_size[(layout, cid)]
                s = run_gate("layout.same_component_same_size", {"kind": "json", "path": kit.path(rel)},
                             facts={"boxes_key": "boxes"})
                row["gates"].append({**s.summary(), "component": cid})
                if not s.ok:
                    problems.append({"layout": layout, "gate": s.gate, "codes": s.codes, "component": cid,
                                     "mismatched": s.details.get("mismatched"),
                                     "fix": "Các chỗ đặt của một component phải cùng kích thước: sửa box trong plan. Nếu "
                                            "đây là CÙNG một hình dùng ở hai cỡ có chủ ý (hai điều khiển khác nhau, ví dụ "
                                            "núm thanh trượt và núm nút gạt): tách thành hai component, component có chỗ "
                                            "đặt lớn nhất giữ master, component nhỏ hơn ghi master {\"kind\": \"derived\", "
                                            "\"of\": \"<id lớn hơn>\"} (một master, mỗi component một cỡ)."})
            shown = shown_reasons(regs, measures) if verdict == "review" else []
            row["components"][cid] = {"verdict": verdict, "reasons": reasons, "codes": codes, "regions": regs,
                                      **({"shown": shown} if shown else {})}
            src = specs.source_of(plan, cid)
            agg = report["components"].setdefault(src, {"verdict": "pass", "codes": [], "layouts": {}})
            agg["layouts"][layout] = {"verdict": verdict, "reasons": reasons,
                                      "ssim": min((x["ssim"] for x in regs.values() if x["ssim"] is not None), default=None),
                                      "delta_e": max((x["delta_e"] for x in regs.values() if x["delta_e"] is not None),
                                                     default=None)}
            shift = _box_shift(regs, measures, codes) if verdict == "block" else None
            if shift is not None:
                # docs note (9): the sprite is right but sits at a fixed offset in every region: the plan box is
                # wrong. That is a plan fix, not a new image (no K8 attempt is spent).
                problems.append({"layout": layout, "component": cid, "codes": ["PLAN_BOX_MISALIGNED"],
                                 "shift_px": shift,
                                 "fix": f"Box của {cid} trong plan lệch {shift[0]:+d}, {shift[1]:+d} px so với demo: "
                                        "dời box trong drafts/plan.json rồi nộp lại bằng `export plan`."})
            elif verdict == "block":
                agg["verdict"] = "block"
                agg["codes"] = list(dict.fromkeys(agg["codes"] + (codes or ["REGION_BLOCKED"])))
                comp_codes[src] = agg["codes"]
            elif verdict == "review" and agg["verdict"] == "pass":
                agg["verdict"] = "review"
            if shown:
                agg["layouts"][layout]["shown"] = shown
        row["blocked"] = sorted(c for c, v in row["components"].items() if v["verdict"] == "block")
        row["needs_review"] = sorted(c for c, v in row["components"].items() if v["verdict"] == "review")
        row["shown"] = sorted(c for c, v in row["components"].items() if v.get("shown"))

    status: dict[str, str] = {}

    def record(tx: store.Tx) -> None:
        r_ = tx.state["runs"]["export"]
        us = M.units_of(r_)
        for cid, codes in comp_codes.items():
            status[cid] = retry.fail(us[cid], codes, "assemble")
            us[cid]["attempts"][-1]["judged"] = M.JUDGED          # under the present rules: not measured again
        tx.write_json(paths.ASSEMBLE_REPORT, report)
        if comp_codes:
            machine.reopen(r_, "export", "masters", "component bị chặn khi ghép: " + ", ".join(sorted(comp_codes)))
            r_["step"] = "component bị chặn khi ghép, làm lại theo K8"

    store.update(kit, record, "export.assemble", "export")
    summary = {"layouts": {name: {"blocked": row["blocked"], "needs_review": row["needs_review"],
                                  "shown": {c: row["components"][c]["shown"] for c in row["shown"]},
                                  "render": row["render"]["path"]} for name, row in report["layouts"].items()},
               "not_delivered": [{"layout": d["layout"], "reason": d["reason"]} for d in not_delivered],
               "report": paths.ASSEMBLE_REPORT}
    if comp_codes:
        units = M.units_of(store.load(kit)["runs"]["export"])
        raise GuiError("ASSEMBLE_BLOCKED", "Component không đạt khi ghép lại so với demo (lỗi chặn, không đưa duyệt): "
                       + ", ".join(f"{c} ({', '.join(v)})" for c, v in sorted(comp_codes.items())), EXIT_GATE,
                       codes=sorted({c for v in comp_codes.values() for c in v}),
                       blocked={c: {"codes": v, "status": status.get(c), "attempts_left": retry.left(units.get(c))}
                                for c, v in comp_codes.items()}, **summary,
                       fix="Gọi `export next`: component bị chặn được làm lại theo K8.")
    if problems:
        codes = sorted({c for p in problems for c in p["codes"]})
        raise blocked("ASSEMBLE_BLOCKED", "Bản ghép chưa đạt: " + ", ".join(codes), codes, problems=problems, **summary)
    used = sorted({i["element"] for d in docs.values() for i in d["items"]})
    inputs = [paths.PLAN, paths.MANIFEST] + [manifest["elements"][k]["file"] for k in used] + sorted(
        {plan["targets"][name]["image"] for name in docs} | set(parents.values()))
    outputs = [paths.ASSEMBLE_REPORT] + [f"{paths.MOCKUPS_DIR}/{name}.json" for name in docs] + [
        f"{paths.MOCKUPS_DIR}/render/{name}.png" for name in docs] + sorted(writes)
    review = sorted(c for c, v in report["components"].items() if v["verdict"] == "review")
    machine.set_stage(kit, "export", "assemble", "passed", inputs=inputs, outputs=outputs,
                      extra={"layouts": sorted(docs), "needs_review": review,
                             "not_delivered": [d["layout"] for d in not_delivered]},
                      step_text=f"đã ghép {len(docs)} màn; {len(review)} component cần người dùng xem")
    return {**summary, "needs_review": review}
