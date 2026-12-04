"""E14 package (design 6.5) for the sprite formats: sprites_png and ui_kit.

    export/delivery/UI/Base/<family>/<name>.png       sprites shared by several places (plan layer "base")
    export/delivery/UI/<screen>/<family>/<name>.png   sprites of one screen
    export/delivery/UI/manifest.json                  every delivered sprite: file, size, role, 9-slice borders
    export/delivery/UI/<screen>/demo/<layout>.png     ui_kit only: the screen assembled from these sprites (Đ4)
    export/delivery_report.json                       gui.delivery_report/2

Only what the form asked for is written; no empty folder, no resource twice.
The new delivery is written inside ONE state write together with its report,
the delivery gates run on it there, and when any of them blocks the whole
write is put back: a delivery exists on disk only if it passed
delivery.quality_gate, delivery.qa_evidence, sprite.visual_review_signed and
the signed approvals of every review stage (runner.approval.for_delivery).
Screens that K8 stopped are listed as not delivered with their reason (Đ6).
"""

from __future__ import annotations

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_ROLE, GuiError
from ..runner import approval as A
from ..runner import specs
from ..runner.run_gate import run_gate
from ..state import machine, store
from ..state import stages as S

ROOT = paths.DELIVERY_DIR
FAMILY_GATES = ("delivery.quality_gate", "delivery.qa_evidence")


def _tree(kit: paths.Kit, plan: dict, manifest: dict, sprite_report: dict, assemble: dict, formats: list[str]) -> tuple[dict, dict, dict]:
    """({delivery path: kit path of the source}, resources, the delivered manifest)."""
    files: dict[str, str] = {}
    resources: dict[str, dict] = {}
    delivered = {"schema": "gui.manifest/2", "note": "Sprite đã giao. file tính từ thư mục này; nine_slice là border (px) "
                 "đã được duyệt, dùng cho Image Type Sliced.", "elements": {}}
    seen: dict[str, str] = {}
    for key, rep in sprite_report["elements"].items():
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
    if "ui_kit" in formats:
        for layout, row in assemble["layouts"].items():
            files[f"{ROOT}/UI/{row['screen']}/demo/{layout}.png"] = row["render"]["path"]
    return files, resources, delivered


def _extra_approvals(run: dict) -> tuple[list[dict], list[str]]:
    require, ids = [], []
    for stage in S.REVIEW_STAGES:
        st = (run.get("stages") or {}).get(stage) or {}
        if st.get("status") == "passed":
            require += st.get("approval_require") or []
            ids += st.get("approvals") or []
    return require, list(dict.fromkeys(ids))


def gates(kit: paths.Kit, run: dict) -> tuple[list[dict], list[dict]]:
    """Run every delivery gate on export/delivery as it is on disk. -> (summaries, failures with details)."""
    sources = kit.read_json(paths.EXPORT_SOURCES, "gui.export.sources/2")
    results, failed = [], []

    def take(r, **more) -> None:
        results.append({**r.summary(), **more})
        if not r.ok:
            failed.append({"gate": r.gate, "codes": r.codes, **more, "details": _short(r.details)})

    for name in FAMILY_GATES:
        take(run_gate(name, {"kind": "kit", "path": kit.root}, facts=specs.delivery_facts(sources)))
    take(run_gate("sprite.visual_review_signed", {"kind": "kit", "path": kit.root}))
    take(run_gate("sprite.nineslice_approved", {"kind": "kit", "path": kit.root}))
    take(run_gate("sprite.unrequested_states", {"kind": "kit", "path": kit.root},
                  facts=specs.set_facts(sources)["sprite.unrequested_states"]))
    require, _ = _extra_approvals(run)
    for n, r in enumerate(A.for_delivery(kit, require)):
        take(r, scope="brief" if n == 0 else "review_stages")
    return results, failed


def _short(details: dict) -> dict:
    keep = ("delivery_listing", "unsupported_formats", "formats_conflict", "undeclared_formats", "sprites", "failed",
            "checked", "elements", "offenders", "quality_gate", "errors")
    out = {k: details[k] for k in keep if k in details}
    if isinstance(out.get("delivery_listing"), dict):
        out["delivery_listing"] = {k: v for k, v in out["delivery_listing"].items() if k != "listed"}
    return out


def package(kit: paths.Kit, force: bool = False) -> dict:
    state = store.load(kit)
    run = machine._active_run(state, "export")
    machine.require_stage(run, "export", "package")
    brief = kit.read_json(paths.BRIEF_EXPORT, "gui.brief.export/2")
    formats = list(brief["formats"])
    other = [f for f in formats if f not in paths.SPRITE_FORMATS]
    if other:
        raise GuiError("FORMAT_NOT_IMPLEMENTED", "Bản skill này chưa giao được định dạng: " + ", ".join(other), EXIT_ROLE)
    plan = kit.read_json(paths.PLAN, "gui.plan/2")
    manifest = kit.read_json(paths.MANIFEST, "gui.manifest/2")
    assemble = kit.read_json(paths.ASSEMBLE_REPORT, "gui.assemble/2")
    sprite_report = kit.read_json(paths.SPRITE_REPORT, "gui.sprite_quality/2")
    old_report = kit.read_json_opt(paths.DELIVERY_REPORT)
    root = kit.path(ROOT)
    old_files = sorted(kit.rel(f) for f in root.rglob("*") if f.is_file()) if root.is_dir() else []
    if old_files and not force and not (isinstance(old_report, dict) and old_report.get("run_id") == run["run_id"]):
        raise GuiError("DELIVERY_EXISTS", "Đã có một bản giao cũ trong export/delivery. Chỉ thay nó khi người dùng yêu "
                       "cầu: chạy `export package --force`.", EXIT_ROLE, files=len(old_files))
    files, resources, delivered = _tree(kit, plan, manifest, sprite_report, assemble, formats)
    manifest_rel = f"{ROOT}/UI/manifest.json"
    _, approval_ids = _extra_approvals(run)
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
              "image_gen": {"approved_max": ig.get("approved_max", 0), "used": ig.get("used", 0),
                            "extra_granted": sum(int(g.get("extra", 0)) for g in ig.get("grants") or [])},
              "image_gen_used": ig.get("used", 0), "limits": limits, "external": {"copies": [], "pending": []}}
    layout_of = {f"{ROOT}/UI/{row['screen']}/demo/{name}.png": name for name, row in assemble["layouts"].items()}
    outcome: dict = {}

    def mutate(tx: store.Tx) -> None:
        for rel in old_files:
            tx.delete(rel)
        listing = []
        for dst, src in sorted(files.items()):
            rec = tx.write_bytes(dst, kit.path(src).read_bytes())
            listing.append({"path": dst, "sha256": rec["after"], "kind": "demo" if dst in layout_of else "sprite",
                            **({"layout": layout_of[dst]} if dst in layout_of else {})})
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
                      inputs=[paths.SPRITE_REPORT, paths.ASSEMBLE_REPORT, paths.MANIFEST] + sorted(set(files.values())),
                      outputs=[paths.DELIVERY_REPORT] + delivered_files,
                      extra={"gate": outcome["results"]},
                      step_text=f"đã đóng gói {len(resources)} sprite cho {len(assemble['layouts'])} màn")
    return {"delivery": ROOT, "report": paths.DELIVERY_REPORT, "formats": formats, "sprites": len(resources),
            "files": len(delivered_files), "layouts": sorted(assemble["layouts"]),
            "not_delivered": [{"layout": d["layout"], "reason": d["reason"]} for d in assemble["not_delivered"]],
            "gates": outcome["results"]}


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
    _, failed = gates(kit, run)
    if failed:
        codes = sorted({c for f in failed for c in f["codes"]})
        raise GuiError("DELIVERY_NOT_VERIFIED", "Gói giao trên đĩa không còn đạt cổng delivery: " + ", ".join(codes),
                       EXIT_GATE, codes=codes, problems=failed,
                       fix="Bỏ file lạ khỏi export/delivery hoặc chạy lại `export package`; rồi gọi `export done`.")
