"""E14 package (design 6.5) for the sprite formats: sprites_png and ui_kit.

    export/delivery/UI/Base/<family>/<name>.png       sprites shared by several places (plan layer "base")
    export/delivery/UI/<screen>/<family>/<name>.png   sprites of one screen
    export/delivery/UI/manifest.json                  every delivered sprite: file, size, role, 9-slice borders
    export/delivery/UI/<screen>/demo/<layout>.png     ui_kit only: the screen assembled from these sprites (Đ4)
    export/delivery/UI/<screen>/masks/<c>__front_<over>.png   the sprite mask of a placement with `front`
    export/delivery/PSD/<layout>.psd                  screen_psd: the PSD built and QA'd in Photoshop (plan P5)
    export/delivery_report.json                       gui.delivery_report/2
    export/archive/<run_id>/delivery/...              an earlier run's delivery, moved here (never deleted)

Only what the form asked for is written; no empty folder, no resource twice.
A delivery left by another run is not a question for the user any more: it is
moved, with its report, to export/archive/<its run_id>/ inside the same state
write (so a reset or a blocked gate puts it back), and the new one takes its place.

The new delivery is written inside ONE state write together with its report,
the delivery gates run on it there, and when any of them blocks the whole
write is put back: a delivery exists on disk only if it passed
delivery.quality_gate, delivery.qa_evidence, sprite.visual_review_signed and
the signed approvals of every review stage. The list of approvals is rebuilt
from the kit's files (export/required.py: brief, plan, manifest, assemble
report), never read from the state (review 4, A1), and the brief on disk must
be the one the form of this run signed (A2).
Before anything is written the skill's own files must match integrity.json
(design 4.4, B2: SKILL_INTEGRITY_FAILED).
Screens that K8 stopped are listed as not delivered with their reason (Đ6).
"""

from __future__ import annotations

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_ROLE, GuiError
from ..runner import approval as A
from ..runner import specs
from ..runner.run_gate import run_gate
from ..state import machine, store

ROOT = paths.DELIVERY_DIR
ARCHIVE = "export/archive"
FAMILY_GATES = ("delivery.quality_gate", "delivery.qa_evidence")
PSD_FORMATS = ("screen_psd", "components_psd")


def _tree(kit: paths.Kit, plan: dict, manifest: dict, sprite_report: dict, assemble: dict, formats: list[str]) -> tuple[dict, dict, dict]:
    """({delivery path: kit path of the source}, resources, the delivered manifest)."""
    files: dict[str, str] = {}
    resources: dict[str, dict] = {}
    delivered = {"schema": "gui.manifest/2", "note": "Sprite đã giao. file tính từ thư mục này; nine_slice là border (px) "
                 "đã được duyệt, dùng cho Image Type Sliced.", "elements": {}}
    seen: dict[str, str] = {}
    sprites = any(f in paths.SPRITE_FORMATS for f in formats)      # P6 (06/12): a PSD-only form delivers no PNG
    for key, rep in (sprite_report["elements"].items() if sprites else ()):
        e = manifest["elements"][key]
        cid = e["component"]
        comp = plan["components"][cid]
        used_by = rep.get("used_by") or []
        screen = assemble["layouts"][used_by[0]]["screen"] if used_by else "Base"
        folder = f"Base/{comp['family']}" if comp["layer"] == "base" else f"{screen}/{comp['family']}"
        rel = f"{folder}/{cid}.png"
        sha = kit.sha(e["file"])
        if sha in seen:
            raise GuiError("DUPLICATE_RESOURCE", f"Hai sprite {seen[sha]} và {key} là cùng một ảnh; gói giao không chứa "
                           "resource trùng. Gộp chúng thành một component trong plan.", EXIT_GATE,
                           codes=["DUPLICATE_RESOURCE"], elements=[seen[sha], key])
        seen[sha] = key
        files[f"{ROOT}/UI/{rel}"] = e["file"]
        ns = e.get("nine_slice") if (e.get("nine_slice") or {}).get("status") == "approved" else None
        border = {k: ns[k] for k in ("left", "right", "top", "bottom")} if ns else None
        resources[key] = {"path": f"{ROOT}/UI/{rel}", "pixel_sha256": sha, "size": [e["width"], e["height"]],
                          "used_by": used_by, "nine_slice": border, "layer": comp["layer"]}
        delivered["elements"][key] = {"file": rel, "width": e["width"], "height": e["height"], "component": cid,
                                      "role": e["role"], "plan_role": e["plan_role"], "used_by": used_by,
                                      **({"nine_slice": border} if border else {}),
                                      **({"label": e["label"]} if e.get("label") else {})}
        masks = _front_masks(plan, cid, comp, (e["width"], e["height"]), assemble)
        if masks:
            delivered["elements"][key]["front_masks"] = []
            for m in masks:
                files[f"{ROOT}/UI/{m['file']}"] = m.pop("png")
                delivered["elements"][key]["front_masks"].append(m)
    if "ui_kit" in formats:
        for layout, row in assemble["layouts"].items():
            files[f"{ROOT}/UI/{row['screen']}/demo/{layout}.png"] = row["render"]["path"]
    if "screen_psd" in formats:                     # plan P5: the PSD the QA measured, as it is
        for layout in assemble["layouts"]:
            files[f"{ROOT}/PSD/{layout}.psd"] = f"export/work/{layout}/psd/{layout}.psd"
    return files, resources, delivered


def _front_masks(plan: dict, cid: str, comp: dict, size: tuple[int, int], assemble: dict) -> list[dict]:
    """User 05/12: a placement with `front` lies below `over`, its polygon part shows in front of it.
    In the game that is a copy of the sprite drawn above `over` with a sprite mask: delivered as a PNG
    of the sprite's own size (white, opaque inside the polygon) under <screen>/masks/."""
    import io as _io

    from PIL import Image, ImageDraw

    out = []
    for n, p in enumerate(comp.get("placements") or []):
        f = p.get("front")
        if not isinstance(f, dict) or p.get("layout") not in assemble["layouts"]:
            continue
        x, y, w, h = (float(v) for v in p["box"])
        sx, sy = size[0] / w, size[1] / h
        pts = [((float(a) - x) * sx, (float(b) - y) * sy) for a, b in f["polygon"]]
        img = Image.new("RGBA", size, (255, 255, 255, 0))
        ImageDraw.Draw(img).polygon(pts, fill=(255, 255, 255, 255))
        buf = _io.BytesIO()
        img.save(buf, "PNG")
        screen = assemble["layouts"][p["layout"]]["screen"]
        suffix = "" if n == 0 else f"_{n + 1}"
        out.append({"file": f"{screen}/masks/{cid}__front_{f['over']}{suffix}.png", "layout": p["layout"],
                    "over": f["over"], "png": buf.getvalue(),
                    "note": f"Đặt {cid} dưới {f['over']}; thêm một bản sao {cid} ngay trên {f['over']} với mask này "
                            "(Sprite Mask / Mask): phần trắng hiện ra trước, phần còn lại nằm sau."})
    return out


def check_integrity() -> None:
    """B2 (design 4.4): a delivery is made only by the skill version integrity.json describes."""
    from ..kit import integrity

    integ = integrity.check()
    if integ["status"] != "ok":
        files = (integ["changed"] + integ["missing"] + integ["extra"])[:20]
        raise GuiError("SKILL_INTEGRITY_FAILED", "Mã của skill khác integrity.json (" + integ["status"] + "): "
                       + (", ".join(files[:5]) or "integrity.json") + ". Không đóng gói / kết thúc khi skill đã bị sửa.",
                       EXIT_GATE, codes=["SKILL_INTEGRITY_FAILED"], integrity={k: integ[k] for k in (
                           "status", "changed", "missing", "extra")},
                       fix="Báo người dùng; cài lại skill (hoặc khôi phục file đã sửa) rồi chạy `kit doctor`.")


def _auto_approved(kit: paths.Kit, run: dict) -> dict:
    plan = kit.read_json_opt(paths.PLAN_REVIEW) or {}
    nine = kit.read_json_opt(paths.NINESLICE_REVIEW) or {}
    return {"plan": plan.get("auto") if plan.get("run_id") == run["run_id"] else None,
            "nine_slice": sorted(k for k, v in (nine.get("elements") or {}).items() if isinstance(v, dict)
                                 and v.get("by") == "auto") if nine.get("run_id") == run["run_id"] else []}


def approvals_used(rows: list[dict]) -> list[str]:
    return list(dict.fromkeys(i for row in rows for i in row["approval_ids"]))


def gates(kit: paths.Kit, run: dict) -> tuple[list[dict], list[dict]]:
    """Run every delivery gate on export/delivery as it is on disk. -> (summaries, failures with details)."""
    from . import required

    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    brief = kit.read_json_opt(paths.BRIEF_EXPORT) or {}
    results, failed = [], []

    def take(r, **more) -> None:
        results.append({**r.summary(), **more})
        if not r.ok:
            failed.append({"gate": r.gate, "codes": r.codes, **more, "details": _short(r.details)})

    facts = specs.delivery_facts(sources)
    if "screen_psd" in (brief.get("formats") or []):  # P5: the PSD's instance groups, as its builder named them
        from ..psd import build as PB

        groups = []
        for layout in sorted(p.parent.parent.name for p in kit.path("export/work").glob("*/psd/ops.json")):
            ops = kit.read_json_opt(f"export/work/{layout}/psd/ops.json")
            if isinstance(ops, dict):
                groups += [g for g in PB.instance_groups(ops) if g not in groups]
        if groups:
            facts["instance_groups"] = groups
    for name in FAMILY_GATES:
        take(run_gate(name, {"kind": "kit", "path": kit.root}, facts=facts))
    if any(f in paths.SPRITE_FORMATS for f in brief.get("formats") or []):   # PNGs are delivered (P6: not for PSD only)
        take(run_gate("sprite.visual_review_signed", {"kind": "kit", "path": kit.root}))
        take(run_gate("sprite.nineslice_approved", {"kind": "kit", "path": kit.root},
                 facts={"layouts": specs.run_layouts(kit.read_json_opt(paths.PLAN))}))
        take(run_gate("sprite.unrequested_states", {"kind": "kit", "path": kit.root},
                      facts=specs.set_facts(sources)["sprite.unrequested_states"]))
    if any(f in PSD_FORMATS for f in brief.get("formats") or []):      # S4: only when a PSD is delivered
        take(run_gate("delivery.background_scope", {"kind": "kit", "path": kit.root},
                      facts={"formats": list(brief.get("formats") or [])}))
    for row in required.for_delivery(kit, run):                       # A1: every review stage, from kit facts
        for r in row.get("results") or []:
            take(r, scope=row["stage"])
        if row["require"] is None or (not row["ok"] and not row.get("results")):
            failed.append({"gate": "data.approval_signed", "codes": row["codes"], "scope": row["stage"],
                           "details": {"reason": row["reason"]}})
    return results, failed


def _short(details: dict) -> dict:
    keep = ("delivery_listing", "unsupported_formats", "formats_conflict", "undeclared_formats", "sprites", "failed",
            "checked", "elements", "offenders", "quality_gate", "errors")
    out = {k: details[k] for k in keep if k in details}
    if isinstance(out.get("delivery_listing"), dict):
        out["delivery_listing"] = {k: v for k, v in out["delivery_listing"].items() if k != "listed"}
    return out


def delivery_digest(kit: paths.Kit) -> dict:
    """{"files": {path: sha256}, "tree_sha256"} of export/delivery as it is on disk."""
    root = kit.path(ROOT)
    files = {kit.rel(f): io.sha256_file(f) for f in sorted(root.rglob("*")) if f.is_file()} if root.is_dir() else {}
    return {"files": files, "tree_sha256": io.sha256_json(files)}


def delivery_changed(kit: paths.Kit, run: dict) -> dict | None:
    """After `export done`: what changed in export/delivery since (None when nothing did, or nothing was recorded)."""
    was = run.get("delivered") if isinstance(run.get("delivered"), dict) else None
    if not was or not isinstance(was.get("files"), dict):
        return None
    now = delivery_digest(kit)
    if now["tree_sha256"] == was.get("tree_sha256"):
        return None
    old, new = was["files"], now["files"]
    return {"changed": sorted(p for p in old if p in new and new[p] != old[p]),
            "missing": sorted(p for p in old if p not in new), "added": sorted(p for p in new if p not in old)}


def old_delivery(kit: paths.Kit, run: dict) -> dict | None:
    """{"files", "run_id"} of a delivery left in export/delivery by ANOTHER run, or None."""
    root = kit.path(ROOT)
    files = [f for f in root.rglob("*") if f.is_file()] if root.is_dir() else []
    if not files:
        return None
    rep = kit.read_json_opt(paths.DELIVERY_REPORT)
    rid = rep.get("run_id") if isinstance(rep, dict) else None
    return None if rid == run.get("run_id") else {"files": len(files), "run_id": rid}


def archive_dir(kit: paths.Kit, old: dict) -> str:
    """export/archive/<run_id of the old delivery>, with a number added when that folder is taken."""
    base = f"{ARCHIVE}/{old.get('run_id') or 'khong_ro_luot'}"
    rel, n = base, 2
    while kit.path(rel).exists():
        rel, n = f"{base}_{n}", n + 1
    return rel


def package(kit: paths.Kit, force: bool = False) -> dict:
    from . import masters as M
    from . import required

    state = store.load(kit)
    run = machine._active_run(state, "export")
    machine.require_stage(run, "export", "package")
    check_integrity()
    A.require_brief(kit, run)                     # A2: the formats read below are the ones the user sent
    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    formats = list(brief["formats"])
    other = [f for f in formats if f not in paths.SPRITE_FORMATS + ("screen_psd",)]
    if other:
        raise GuiError("FORMAT_NOT_IMPLEMENTED", "Bản skill này chưa giao được định dạng: " + ", ".join(other), EXIT_ROLE)
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    assemble = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    sprite_report = kit.read_json(paths.SPRITE_REPORT, "gui.sprite_quality/2")
    root = kit.path(ROOT)
    old_files = sorted(kit.rel(f) for f in root.rglob("*") if f.is_file()) if root.is_dir() else []
    old = old_delivery(kit, run)                  # --force is kept for old command lines; it changes nothing now
    archive = archive_dir(kit, old) if old else None
    files, resources, delivered = _tree(kit, plan, manifest, sprite_report, assemble, formats)
    manifest_rel = f"{ROOT}/UI/manifest.json"
    approval_ids = approvals_used(required.for_delivery(kit, run))
    b = M.budget(kit, run)
    ig = run["image_gen"]
    limits = []
    if brief.get("requested_states"):
        limits.append("Trạng thái " + ", ".join(brief["requested_states"]) + " được yêu cầu trong form nhưng bản skill "
                      "này chưa sinh sprite trạng thái; chỉ có trạng thái normal.")
    if any(row.get("texts") for row in assemble["layouts"].values()):
        limits.append("Chữ là live text, không nằm trong sprite. Ảnh ghép dùng font mặc định khi kit không có font "
                      "trong fonts/, nên chữ có thể khác font của demo.")
    report = {"schema": "gui.delivery_report/2", "run_id": run["run_id"], "created": io.now(), "formats": formats,
              "layouts": sorted(assemble["layouts"]), "files": [], "resources": resources, "gates": [],
              "approvals_used": approval_ids, "not_native": {},
              "reviewed_by_user": {name: row.get("needs_review") or [] for name, row in assemble["layouts"].items()
                                   if row.get("needs_review")},
              "not_delivered": assemble["not_delivered"],
              "image_gen": {"approved_max": b["approved_max"], "retry_reserve": b["retry_reserve"], "used": b["used"],
                            "extra_granted": b["extra_granted"],
                            "grants": [{k: g.get(k) for k in ("extra", "question_id", "delegation", "evidence", "at")}
                                       for g in ig.get("grants") or []]},
              "user_answers": list(run.get("answers") or []),
              "delegations": _delegations(kit, run),
              "nine_slice_declined": _declined(kit, run),
              # Luồng (09/12): what passed with nothing for the user to decide (plan carried, 9-slices proved)
              "auto_approved": _auto_approved(kit, run),
              # S5: regions of the demo the approved plan declares as NOT exported (an ad slot), delivered screens only
              "placeholders": [{**ph, "screen": plan["targets"][ph["layout"]]["screen"]}
                               for ph in _placeholders(plan) if ph["layout"] in assemble["layouts"]],
              "image_gen_used": b["used"], "limits": limits, "external": {"copies": [], "pending": []}}
    layout_of = {f"{ROOT}/UI/{row['screen']}/demo/{name}.png": name for name, row in assemble["layouts"].items()}
    outcome: dict = {}

    def mutate(tx: store.Tx) -> None:
        if archive:                                 # another run's delivery: kept in the archive, not deleted
            for rel in old_files:
                tx.write_bytes(f"{archive}/{rel[len('export/'):]}", kit.path(rel).read_bytes())
            if kit.path(paths.DELIVERY_REPORT).is_file():
                tx.write_bytes(f"{archive}/delivery_report.json", kit.path(paths.DELIVERY_REPORT).read_bytes())
            report["archived"] = {"run_id": old["run_id"], "folder": archive, "files": len(old_files)}
        for rel in old_files:
            tx.delete(rel)
        listing = []
        for dst, src in sorted(files.items()):
            mask = isinstance(src, bytes)                   # made here from the approved plan (`front`)
            rec = tx.write_bytes(dst, src if mask else kit.path(src).read_bytes())
            kind = "mask" if mask else "demo" if dst in layout_of else "psd" if dst.endswith(".psd") else "sprite"
            listing.append({"path": dst, "sha256": rec["after"], "kind": kind,
                            **({"layout": layout_of[dst]} if dst in layout_of else {})})
        if delivered["elements"]:
            rec = tx.write_json(manifest_rel, delivered)
            listing.append({"path": manifest_rel, "sha256": rec["after"], "kind": "manifest"})
        report["files"] = listing
        tx.write_json(paths.DELIVERY_REPORT, report)
        results, failed = gates(kit, tx.state["runs"]["export"])
        outcome.update(results=results, failed=failed)
        if failed:
            codes = sorted({c for f in failed for c in f["codes"]})
            raise GuiError("PACKAGE_BLOCKED", "Gói giao bị cổng delivery chặn, chưa có gì được giao: " + ", ".join(codes),
                           EXIT_GATE, codes=codes, problems=failed,
                           fix="Sửa nguyên nhân trong problems rồi chạy lại `export package`.")
        report["gates"] = results
        tx.write_json(paths.DELIVERY_REPORT, report)

    try:
        store.update(kit, mutate, "export.package", "export")
    except GuiError as exc:
        if exc.code == "PACKAGE_BLOCKED":
            machine.set_stage(kit, "export", "package", "blocked", reason="gói giao bị cổng delivery chặn",
                              extra={"codes": exc.extra["codes"], "problems": exc.extra["problems"]},
                              step_text="gói giao chưa đạt cổng delivery")
        raise
    _prune_empty(root)
    delivered_files = [f["path"] for f in report["files"]]
    machine.set_stage(kit, "export", "package", "passed",
                      inputs=[paths.SPRITE_REPORT, paths.ASSEMBLE_REPORT, paths.MANIFEST] + sorted({v for v in files.values() if isinstance(v, str)}),
                      outputs=[paths.DELIVERY_REPORT] + delivered_files,
                      extra={"gate": outcome["results"]},
                      step_text=f"đã đóng gói {len(resources)} sprite cho {len(assemble['layouts'])} màn")
    return {"delivery": ROOT, "report": paths.DELIVERY_REPORT, "formats": formats, "sprites": len(resources),
            "files": len(delivered_files), "archived": report.get("archived"), "layouts": sorted(assemble["layouts"]),
            "not_delivered": [{"layout": d["layout"], "reason": d["reason"]} for d in assemble["not_delivered"]],
            "gates": outcome["results"]}


def _delegations(kit: paths.Kit, run: dict) -> list[dict]:
    """Q4: every delegation the user signed for this run, and every time one was used."""
    from ..state import delegation as DG

    used = DG.uses(kit, run)
    return [{"id": d["id"], "approval_id": d["evidence"]["approval_id"], "scope": d["scope"], "limits": d["limits"],
             "granted_at": d["granted_at"], "expires_at": d["expires_at"], "quote": d["evidence"]["quote"],
             "uses": [u for u in used if u["delegation"] == d["id"]]}
            for d in DG.granted_lines(kit, str(run["run_id"])).values()]


def _placeholders(plan: dict) -> list[dict]:
    from . import plan as PL

    return PL.placeholders(plan)


def _declined(kit: paths.Kit, run: dict) -> list[dict]:
    """Components the user answered "Không dùng 9-slice" for in this run: delivered as fixed sprites."""
    from ..ask import approvals as AP

    out = []
    for rec in AP.effective(kit.root)["records"].values():
        if rec["kind"] == "nineslice" and rec["answer"]["value"] == "reject" \
                and (rec.get("binds") or {}).get("run_id") == run["run_id"]:
            out.append({"element": rec["subject"]["id"], "note": rec["answer"].get("note") or "", "at": rec["at"],
                        "approval_id": rec["id"]})
    return sorted(out, key=lambda d: d["element"])


def _prune_empty(root) -> None:
    if not root.is_dir():
        return
    for folder in sorted((d for d in root.rglob("*") if d.is_dir()), key=lambda d: len(d.parts), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()


def verify(kit: paths.Kit) -> None:
    """Before `export done`: the delivery on disk still passes every delivery gate (a file added,
    removed or changed after packaging blocks the run)."""
    run = store.load(kit)["runs"].get("export") or {}
    if ((run.get("stages") or {}).get("package") or {}).get("status") != "passed":
        return                                           # machine.done reports the unfinished stage
    check_integrity()                                    # B2: the delivery is closed only by an intact skill
    _, failed = gates(kit, run)
    if failed:
        codes = sorted({c for f in failed for c in f["codes"]})
        raise GuiError("DELIVERY_NOT_VERIFIED", "Gói giao trên đĩa không còn đạt cổng delivery: " + ", ".join(codes),
                       EXIT_GATE, codes=codes, problems=failed,
                       fix="Bỏ file lạ khỏi export/delivery hoặc chạy lại `export package`; rồi gọi `export done`.")
